# Pomodoro Task Tracker

Terminal-based Pomodoro timer with task tracking and local file storage.

## Usage

```bash
python3 main.py
```

## Controls

| Key | Action |
|-----|--------|
| A | Add new task |
| D | Delete selected task |
| C | Complete selected task |
| S | Start timer |
| P | Pause timer |
| R | Reset timer |
| K | Skip current session |
| Up/Down | Navigate tasks |
| Q | Quit |

## Data Storage

Tasks and sessions are stored in `~/.pomodoro_tracker/`:
- `tasks.json` - Task list
- `sessions.json` - Completed session history

## Features

- 25-minute work sessions
- 5-minute short breaks
- 15-minute long breaks (every 4 pomodoros)
- Task management with completion tracking
- Visual progress bar
- Session history logging
