![Lint-free](https://github.com/nyu-software-engineering/containerized-app-exercise/actions/workflows/lint.yml/badge.svg)

[![ML client CI](https://github.com/software-students-fall2026/containerized-app-exercise-Team1/actions/workflows/ml-ci.yml/badge.svg?branch=main)](https://github.com/software-students-fall2026/containerized-app-exercise-Team1/actions/workflows/ml-ci.yml)

[![Web app CI](https://github.com/software-students-fall2026/containerized-app-exercise-Team1/actions/workflows/web-ci.yml/badge.svg?branch=main)](https://github.com/software-students-fall2026/containerized-app-exercise-Team1/actions/workflows/web-ci.yml)


# Containerized App Exercise

Build a containerized app that uses machine learning. See [instructions](./instructions.md) for details.


# Fruit Ninja

Slice as much fruit as you can in 60 seconds. Each fruit is worth 10 points. In **manual mode**, click and drag the mouse to slice. In **gesture mode**, move your index finger in front of your webcam to control the blade. The leaderboard shows the highest saved scores.

Built for the [Containerized App Exercise](./instructions.md).

## Team

| Team member | Role |
| --- | --- |
| [Andy Chi](https://github.com/ac11238) | Web App |
| [Kathy Lin](https://github.com/lkykathy) | ML Client |
| [Leslie Sampaney](https://github.com/Leslie-Sampaney) | Database |

## How gesture tracking works

The browser captures webcam frames and sends them to the Flask web app. The web app forwards each frame to the ML client, where MediaPipe detects the player's index fingertip. When a hand is found, the client returns the fingertip coordinates so the browser can position the blade.

Every tenth frame, the ML client attempts to save a tracking record in MongoDB. Each record includes the frame ID, whether a hand was found, and how long inference took. Manual mode uses the mouse and does not generate webcam tracking records.

## Run the game locally

### 1. Install the prerequisites

Install Git and Docker with Docker Compose. On macOS or Windows, start Docker Desktop. On Linux, start Docker Engine and make sure the Compose plugin is installed. Check that Docker and Compose are available:

```sh
docker info
docker compose version
```

The first build needs internet access to download the container images, Python packages, and MediaPipe model. A webcam is required only for gesture mode.

### 2. Clone the repository

```sh
git clone https://github.com/software-students-fall2026/containerized-app-exercise-Team1.git
cd containerized-app-exercise-Team1
```

Run the remaining commands from this folder, which contains `docker-compose.yml`.

### 3. Create the environment file

Copy `env.example` to a file named `.env` in the repository root. On macOS or Linux, the following command preserves an existing `.env`:

```sh
cp -n env.example .env
```

Check that `.env` contains these settings:

```dotenv
MONGO_URI=mongodb://mongodb:27017/
MONGO_DB=fruit_ninja
ML_CLIENT_URL=http://ml-client:5000/track
```

`mongodb` is the MongoDB service name inside Docker Compose. `fruit_ninja` is the database shared by the web app and ML client. The web app reaches the ML client's tracking endpoint through the `ml-client` service.

### 4. Start all three containers

```sh
docker compose up --build -d
docker compose ps
```

Look for `mongodb`, `ml-client`, and `web-app` in the output. Docker Compose starts MongoDB from the official `mongo:6.0` image and builds the ML client and web app from their Dockerfiles.

Open [http://localhost:8080](http://localhost:8080) in your browser.

### 5. Play a round

- **Manual mode:** Hold down the mouse button and drag across the fruit.
- **Gesture mode:** Allow webcam access when prompted. Hold one hand in view and move your index finger across the fruit.

When the timer reaches zero, the game displays your final score. Select **Play Again** to start another round or **Main Menu** to switch modes.

## Database

Docker Compose sets up MongoDB automatically. No separate MongoDB installation, starter data, or import step is required. MongoDB creates the `fruit_ninja` database and its collections as the app first writes to them.

| Collection | What the app stores | How the app uses it |
| --- | --- | --- |
| `tracking_results` | Sampled webcam frame results, including the frame ID, detection result, and inference time | The ML client writes the records during gesture play. The web app can read recent results. |
| `scores` | The final score, game mode, and time the score was saved | The web app saves scores and reads the highest ones for the leaderboard. |

Docker Compose stores MongoDB data in the named volume `mongo-data`, so saved scores and tracking records persist when you stop and restart the containers.

### Verify tracking records

Play in **gesture mode** for a few seconds, then run:

```sh
docker compose exec mongodb mongosh fruit_ninja --quiet --eval 'db.tracking_results.find().sort({created_at: -1}).limit(3).toArray()'
```

This displays up to three recent tracking records. Look for `frame_id`, `found`, and `created_at`. A record with `found: false` means the frame was processed but no hand was detected.

### Verify saved scores

Finish a round in either mode, then run:

```sh
docker compose exec mongodb mongosh fruit_ninja --quiet --eval 'db.scores.find({}, {_id: 0, score: 1, mode: 1, created_at: 1}).sort({score: -1}).limit(10).toArray()'
```

This displays up to ten saved scores, highest first. If you have only played in manual mode, you can have saved scores even while `tracking_results` is empty.

## Stop and restart

To stop the containers after playing:

```sh
docker compose stop
```

To restart the same containers later:

```sh
docker compose start
```

If you change the application code, rebuild and start the containers:

```sh
docker compose up --build -d
```

To inspect startup or connection errors:

```sh
docker compose logs web-app ml-client mongodb
```