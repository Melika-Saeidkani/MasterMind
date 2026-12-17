# Master Mind 🎮

A graphical number-based code-breaking game developed using Python and Tkinter.

## About the Project

Master Mind is an interactive puzzle game in which players attempt to discover a randomly generated secret number within a limited time and number of attempts.

The game provides three difficulty levels and a scoring system to make the gameplay more challenging and engaging.

## Features

- Three difficulty levels: Easy, Medium, and Hard.
- Random secret number generation.
- 60-second countdown timer.
- Different numbers of attempts based on difficulty.
- Color-coded feedback:
  - 🟢 Green: Correct digit and position.
  - 🟡 Yellow: Correct digit, wrong position.
  - 🔴 Red: Digit does not exist in the secret number.
- Heart-based hint system.
- Pause, resume, and restart functionality.
- Score calculation and bonus hearts.
- Player profiles and leaderboard.
- Persistent local score storage using JSON.
- Graphical user interface with a dark-themed design.

## Difficulty Levels

| Level  | Digits | Attempts |
|--------|--------|----------|
| Easy   | 3      | 5        |
| Medium | 4      | 7        |
| Hard   | 5      | 10       |

Each game session has a 60-second time limit.

## Technologies Used

- Python 3.10+
- Tkinter
- JSON
- Random
- OS
