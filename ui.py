import curses
import time
import threading
from timer import PomodoroTimer, TimerState, SessionType
from storage import (
    load_tasks, add_task, complete_task, delete_task,
    increment_pomodoro, save_session, get_task
)


class PomodoroUI:
    def __init__(self, stdscr):
        self.stdscr = stdscr
        self.timer = PomodoroTimer()
        self.timer.set_callback(self._on_session_complete)
        self.selected_task_id = None
        self.tasks = load_tasks()
        self.running = True
        self.message = ""
        self.message_time = 0
        self.adding_task = False
        self.new_task_input = ""
        self.scroll_offset = 0

        curses.curs_set(0)
        curses.start_color()
        curses.use_default_colors()
        curses.init_pair(1, curses.COLOR_RED, -1)
        curses.init_pair(2, curses.COLOR_GREEN, -1)
        curses.init_pair(3, curses.COLOR_YELLOW, -1)
        curses.init_pair(4, curses.COLOR_CYAN, -1)
        curses.init_pair(5, curses.COLOR_WHITE, -1)
        curses.init_pair(6, curses.COLOR_BLACK, curses.COLOR_WHITE)

    def _on_session_complete(self, session_type, duration):
        if self.selected_task_id:
            save_session(self.selected_task_id, duration, session_type.value)
            if session_type == SessionType.WORK:
                increment_pomodoro(self.selected_task_id)

        if session_type == SessionType.WORK:
            self.message = "Work session complete! Time for a break."
        else:
            self.message = "Break over! Ready to focus?"

        self.message_time = time.time()

    def _refresh_tasks(self):
        self.tasks = load_tasks()

    def _draw_header(self):
        h, w = self.stdscr.getmaxyx()
        title = "  POMODORO TASK TRACKER  "
        self.stdscr.attron(curses.color_pair(4) | curses.A_BOLD)
        self.stdscr.addstr(0, 0, title.center(w)[:w-1])
        self.stdscr.attroff(curses.color_pair(4) | curses.A_BOLD)
        self.stdscr.addstr(1, 0, "=" * (w - 1))

    def _draw_timer(self, y):
        h, w = self.stdscr.getmaxyx()

        state_colors = {
            TimerState.STOPPED: curses.color_pair(5),
            TimerState.RUNNING: curses.color_pair(1) | curses.A_BOLD,
            TimerState.PAUSED: curses.color_pair(3),
        }

        session_names = {
            SessionType.WORK: "WORK",
            SessionType.SHORT_BREAK: "SHORT BREAK",
            SessionType.LONG_BREAK: "LONG BREAK",
        }

        session_label = session_names.get(self.timer.session_type, "WORK")
        self.stdscr.addstr(y, 2, f"Session: {session_label}", curses.color_pair(4))

        timer_str = self.timer.get_time_string()
        color = state_colors.get(self.timer.state, curses.color_pair(5))
        self.stdscr.addstr(y + 1, 2, f"Timer: {timer_str} ", color)

        state_str = self.timer.state.value.upper()
        self.stdscr.addstr(y + 1, 22, f"[{state_str}]", color)

        progress = self.timer.get_progress()
        bar_width = 30
        filled = int(bar_width * progress)
        bar = "[" + "#" * filled + "-" * (bar_width - filled) + "]"
        self.stdscr.addstr(y + 2, 2, f"Progress: {bar}", curses.color_pair(2))

        pomodoro_dots = ""
        for i in range(self.timer.pomodoros_before_long):
            if i < self.timer.completed_pomodoros:
                pomodoro_dots += "(*) "
            else:
                pomodoro_dots += "( ) "
        self.stdscr.addstr(y + 3, 2, f"Pomodoros: {pomodoro_dots}", curses.color_pair(3))

        self.stdscr.addstr(y + 4, 2, f"Total completed: {self.timer.total_pomodoros}", curses.color_pair(5))

        return y + 6

    def _draw_tasks(self, y):
        h, w = self.stdscr.getmaxyx()

        self.stdscr.addstr(y, 2, "TASKS:", curses.color_pair(4) | curses.A_BOLD)
        y += 1

        if not self.tasks:
            self.stdscr.addstr(y, 4, "No tasks yet. Press [A] to add one.", curses.color_pair(5))
            return y + 2

        max_display = h - y - 6
        if max_display < 1:
            max_display = 1

        visible_tasks = self.tasks[self.scroll_offset:self.scroll_offset + max_display]

        for i, task in enumerate(visible_tasks):
            idx = self.scroll_offset + i
            if y + i >= h - 3:
                break

            task_id = task["id"]
            is_selected = task_id == self.selected_task_id
            is_completed = task.get("completed", False)

            prefix = ">> " if is_selected else "   "
            check = "[x]" if is_completed else "[ ]"
            pomodoros = f"({task.get('pomodoros', 0)} pomodoros)"

            if is_completed:
                color = curses.color_pair(5) | curses.A_DIM
            elif is_selected:
                color = curses.color_pair(6)
            else:
                color = curses.color_pair(5)

            title = task["title"][:40]
            line = f"{prefix}{check} #{task_id} {title} {pomodoros}"
            self.stdscr.addstr(y + i, 2, line[:w-4], color)

        y += len(visible_tasks) + 1

        if self.scroll_offset > 0:
            self.stdscr.addstr(y, 2, "  ^ more above", curses.color_pair(5))
            y += 1
        if self.scroll_offset + max_display < len(self.tasks):
            self.stdscr.addstr(y, 2, "  v more below", curses.color_pair(5))
            y += 1

        return y + 1

    def _draw_message(self, y):
        if self.message and (time.time() - self.message_time < 3):
            h, w = self.stdscr.getmaxyx()
            self.stdscr.addstr(y, 2, self.message[:w-4], curses.color_pair(2) | curses.A_BOLD)
        return y + 1

    def _draw_help(self, y):
        h, w = self.stdscr.getmaxyx()
        help_text = (
            "[A] Add task  [D] Delete  [C] Complete  "
            "[S] Start  [P] Pause  [R] Reset  [K] Skip  [Q] Quit"
        )
        self.stdscr.addstr(y, 2, help_text[:w-4], curses.color_pair(5))

    def _draw_add_task_prompt(self, y):
        if self.adding_task:
            h, w = self.stdscr.getmaxyx()
            prompt = f"New task: {self.new_task_input}_"
            self.stdscr.addstr(y, 2, prompt[:w-4], curses.color_pair(3) | curses.A_BOLD)
            return y + 1
        return y

    def draw(self):
        self.stdscr.erase()
        h, w = self.stdscr.getmaxyx()

        self._draw_header()
        y = self._draw_timer(3)
        y = self._draw_tasks(y)
        y = self._draw_message(y)
        y = self._draw_add_task_prompt(y)
        self._draw_help(h - 2)

        self.stdscr.refresh()

    def handle_input(self, key):
        if self.adding_task:
            self._handle_add_task_input(key)
            return

        if key == ord('q') or key == ord('Q'):
            self.timer.stop()
            self.running = False
        elif key == ord('a') or key == ord('A'):
            self.adding_task = True
            self.new_task_input = ""
        elif key == ord('d') or key == ord('D'):
            if self.selected_task_id:
                delete_task(self.selected_task_id)
                self._refresh_tasks()
                self.selected_task_id = None
                self.message = "Task deleted."
                self.message_time = time.time()
        elif key == ord('c') or key == ord('C'):
            if self.selected_task_id:
                result = complete_task(self.selected_task_id)
                if result:
                    self._refresh_tasks()
                    self.message = "Task completed!"
                    self.message_time = time.time()
        elif key == ord('s') or key == ord('S'):
            self.timer.start(self.selected_task_id)
        elif key == ord('p') or key == ord('P'):
            self.timer.pause()
        elif key == ord('r') or key == ord('R'):
            self.timer.reset()
        elif key == ord('k') or key == ord('K'):
            self.timer.skip()
        elif key == curses.KEY_UP or key == ord('k'):
            self._move_selection(-1)
        elif key == curses.KEY_DOWN or key == ord('j'):
            self._move_selection(1)
        elif key == 27:
            self.timer.stop()
            self.running = False

    def _handle_add_task_input(self, key):
        if key == 27:
            self.adding_task = False
            self.new_task_input = ""
        elif key == 10:
            if self.new_task_input.strip():
                task = add_task(self.new_task_input.strip())
                self._refresh_tasks()
                self.selected_task_id = task["id"]
                self.message = f"Task '{task['title']}' added!"
                self.message_time = time.time()
            self.adding_task = False
            self.new_task_input = ""
        elif key in (curses.KEY_BACKSPACE, 127, 8):
            self.new_task_input = self.new_task_input[:-1]
        elif 32 <= key <= 126:
            self.new_task_input += chr(key)

    def _move_selection(self, direction):
        if not self.tasks:
            return

        current_idx = 0
        for i, task in enumerate(self.tasks):
            if task["id"] == self.selected_task_id:
                current_idx = i
                break

        new_idx = current_idx + direction
        if 0 <= new_idx < len(self.tasks):
            self.selected_task_id = self.tasks[new_idx]["id"]

            h, w = self.stdscr.getmaxyx()
            max_display = h - 12
            if max_display < 1:
                max_display = 1

            if new_idx < self.scroll_offset:
                self.scroll_offset = new_idx
            elif new_idx >= self.scroll_offset + max_display:
                self.scroll_offset = new_idx - max_display + 1

    def run(self):
        self.stdscr.nodelay(True)
        self.stdscr.timeout(100)

        while self.running:
            self.draw()
            try:
                key = self.stdscr.getch()
                if key != -1:
                    self.handle_input(key)
            except curses.error:
                pass


def main(stdscr):
    ui = PomodoroUI(stdscr)
    ui.run()


if __name__ == "__main__":
    curses.wrapper(main)
