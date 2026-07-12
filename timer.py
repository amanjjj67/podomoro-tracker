import time
import threading
from enum import Enum


class TimerState(Enum):
    STOPPED = "stopped"
    RUNNING = "running"
    PAUSED = "paused"


class SessionType(Enum):
    WORK = "work"
    SHORT_BREAK = "short_break"
    LONG_BREAK = "long_break"


class PomodoroTimer:
    def __init__(self):
        self.work_duration = 25 * 60
        self.short_break = 5 * 60
        self.long_break = 15 * 60
        self.pomodoros_before_long = 4

        self.state = TimerState.STOPPED
        self.session_type = SessionType.WORK
        self.remaining = 0
        self.completed_pomodoros = 0
        self.total_pomodoros = 0

        self._thread = None
        self._lock = threading.Lock()
        self._callback = None

    def set_callback(self, callback):
        self._callback = callback

    def start(self, task_id: int = None):
        with self._lock:
            if self.state == TimerState.RUNNING:
                return
            if self.state == TimerState.PAUSED:
                self.state = TimerState.RUNNING
                self._start_thread()
                return

            self.task_id = task_id
            self._select_session_duration()
            self.state = TimerState.RUNNING
            self._start_thread()

    def _select_session_duration(self):
        if self.session_type == SessionType.WORK:
            self.remaining = self.work_duration
        elif self.session_type == SessionType.SHORT_BREAK:
            self.remaining = self.short_break
        else:
            self.remaining = self.long_break

    def pause(self):
        with self._lock:
            if self.state == TimerState.RUNNING:
                self.state = TimerState.PAUSED

    def stop(self):
        with self._lock:
            self.state = TimerState.STOPPED
            self.remaining = 0

    def reset(self):
        with self._lock:
            self.state = TimerState.STOPPED
            self.remaining = 0
            self.session_type = SessionType.WORK
            self.completed_pomodoros = 0

    def skip(self):
        self._on_timer_complete()

    def _start_thread(self):
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self):
        while self.state == TimerState.RUNNING and self.remaining > 0:
            time.sleep(1)
            with self._lock:
                if self.state == TimerState.RUNNING:
                    self.remaining -= 1
                    if self.remaining <= 0:
                        self._on_timer_complete()
                        return

    def _on_timer_complete(self):
        completed_type = self.session_type
        remaining_at_complete = self.remaining

        with self._lock:
            if self.session_type == SessionType.WORK:
                self.completed_pomodoros += 1
                self.total_pomodoros += 1

                if self.completed_pomodoros >= self.pomodoros_before_long:
                    self.session_type = SessionType.LONG_BREAK
                    self.completed_pomodoros = 0
                else:
                    self.session_type = SessionType.SHORT_BREAK
            else:
                self.session_type = SessionType.WORK

            self.state = TimerState.STOPPED
            self._select_session_duration()

        if self._callback:
            self._callback(completed_type, remaining_at_complete)

    def get_time_string(self) -> str:
        minutes = self.remaining // 60
        seconds = self.remaining % 60
        return f"{minutes:02d}:{seconds:02d}"

    def get_progress(self) -> float:
        if self.session_type == SessionType.WORK:
            total = self.work_duration
        elif self.session_type == SessionType.SHORT_BREAK:
            total = self.short_break
        else:
            total = self.long_break

        if total == 0:
            return 0.0
        return 1.0 - (self.remaining / total)
