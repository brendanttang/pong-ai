# pong-ai

A pong bot for the UofT first-year engineering science PongAIvsAI bot-vs-bot tournament.

## Features

- **Exact prediction:** the bot treats the table as infinitely many stacked, alternately flipped copies, folding the final position back onto the real table.
- **Attack:** the bot can find a shot the opponent cannot reach in time (guaranteed win), if one exists.
- **Safe shot:** the bot can find a shot for which there exists a waiting spot where the opponent cannot attack (guaranteed return), if one exists.

## How it works

Each frame, `pong_ai` receives the paddles, the ball and the table size, and returns `"up"`, `"down"` or `None`. The steps:

1. **Velocity:** measured from frame-to-frame displacement, and stored in `Memory` object for each side. 
2. **Ball coming towards me:** list every possible shot from my paddle, then rank them: win > safe > least bad. Head to the centre if impossible to return the ball.
3. **Ball going away:** move to the middle of the range of spots that covers all the opponent's replies.

## Getting Started

### Prerequisites

- Python 3.6 or newer
- `pygame`, for watching games in `game.py`

### Installation

```bash
git clone https://github.com/brendanttang/pong-ai
cd pong-ai
pip install pygame
```

## Usage

Run a game between any two bots:

```bash
cd testing
python3 game.py bot-1 bot-2
```

You must enter the version tags of the bots only. For example, `V1_0` loads `pong_ai_V1_0.py`.

## Project structure

```text
pong-ai/
├── pong-starter-files/
│   ├── chaser_ai.py        # Starter bot to beat
│   └── PongAIvsAI.py       # Original game engine and window
├── testing/
│   ├── game.py             # Modified game for quicker testing
│   └── pong_ai_VX.py       # All versions of pong bot
├── .gitignore
├── pong_ai.py              # Working copy of pong bot
└── README.md
```

## Results

In a 100-point game against the following bots (dust 0, timeout on):

| Opponent | Score |
| --- | --- |
| `chaser_ai` (starter bot) | 100–0 |
| ESC180 Pong Contest champion, 2020 ([LindyZh/Pongbot](https://github.com/LindyZh/Pongbot)) | 100–6 |
| ESC180 Pong Contest champion, 2022 ([AG2048/PongAI](https://github.com/AG2048/PongAI)) | 100–15 |