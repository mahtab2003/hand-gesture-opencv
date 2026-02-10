# Gesture Control System

## Overview
The **Gesture Control System** is a precision-first, vision-based input device that transforms your hand into a high-fidelity controller. Unlike basic gesture scripts, this system employs a three-layer architecture with state-locking, non-linear sensitivity curves, and "Sci-Fi" visual feedback to ensure pixel-perfect accuracy.

## Features
- **Pointer Control**: Move the mouse cursor with Index+Middle finger precision.
- **Click Interaction**: Pinch your thumb and index finger to perform clicks with ripple feedback.
- **Strict State Machine**: Prevents accidental clicks or jitter by enforcing strict poses.
- **HUD Interface**: "Sci-Fi" style visualization with skeleton tracking and active region feedback.
- **Zoom Mode**: Use the "Rocking" gesture (Index + Pinky) to zoom in/out or control volume.
- **Configurable**: External `config.json` to tune sensitivity, smoothing, and UI.
- **Stability Lock**: Clicks are only registered when the cursor is relatively still, preventing "slip-clicks" during movement.
- **Fail-safe**: Automatic cutoff if the mouse is moved to the screen corner.

---

## Installation

### Prerequisites
- Python 3.8+
- A webcam

### Setup
1.  **Navigate** to the project directory.
2.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

## Usage
1.  Run the main application:
    ```bash
    python main.py
    ```
2.  **Controls Summary**:
    - **Move**: Extend **Index + Middle** fingers (others folded).
    - **Click**: Pinch **Thumb + Index** (while moving).
    - **Scroll**: Extend **3 Fingers** (Index+Middle+Ring).
    - **Zoom**: Extend **Index + Pinky** (Rock Sign 🤘). Move hand Up/Down.
    - **Quit**: Press `q` while the camera window is active.

## Configuration
Edit `config.json` to customize behavior:
```json
{
    "physics": {
        "frame_margin": 0.2,       // Size of active region (0.1 - 0.4)
        "smoothing_alpha": 0.1,    // 0.01 (Smooth) to 1.0 (Fast)
        "speed_gain": 15.0         // Mouse speed multiplier
    },
    "gestures": {
        "zoom_sensitivity": 0.1,   // How fast zoom triggers
        "click_stability_threshold": 0.02 // Max movement speed allowed for a click
    }
}
```

---

# System Manual & Deep Dive

## 1. Architecture & Logic Flow

The system operates on a strictly decoupled loop. Data flows from the camera to the screen through a series of filters and state machines.

```mermaid
graph TD
    subgraph Vision Layer
        Cam[Webcam Input] -->|Raw Frame| MP[MediaPipe Hands]
        MP -->|Landmarks 21 pts| Agent
    end

    subgraph Agent Layer [The Brain]
        Agent -->|filters| StableBuffer[Stability Buffer]
        StableBuffer -->|Confirms| StateMachine{State Machine}
        
        StateMachine -- Index+Middle Ext --> Moving[State: MOVING]
        StateMachine -- Index+Middle+Ring Ext --> Scroll[State: SCROLLING]
         StateMachine -- Index+Pinky Ext --> Zoom[State: ZOOMING]
        StateMachine -- Folded/Other --> Idle[State: IDLE]
        
        Moving -->|Pinch Detect| Click[Action: CLICK]
        Moving -->|Calculate| Physics[Physics Engine]
    end

    subgraph Action Layer
        Physics -->|Active Region Map| Clamp[Zone Clamping]
        Clamp -->|Non-Linear SCaling| Curve[Power Curve ^1.5]
        Curve -->|Dynamic Smoothing| EMA[Exponential Moving Avg]
        EMA -->|Execute| OS[OS Mouse/Keyboard]
    end
```

## 2. Visual Interface (HUD) guide

The system features a **Sci-Fi Head-Up Display** to provide real-time feedback.

### **The Skeleton**
- **Cyan Bones**: Active fingers (Index & Middle). These are the control surfaces.
- **Dark Blue Bones**: Inactive fingers. These should be folded to avoid accidental triggers.
- **Joints**: White pivot points track your hand topology.

### **The Active Region (Yellow Brackets)**
- **What is it?** A "virtual monitor" inside your camera frame.
- **How to use**: You do **NOT** need to reach the edges of the video. Moving your hand from the left bracket to the right bracket covers your **entire** screen.
- **Benefit**: Keeps movements small, ergonomic, and centered.

### **Motion Trail (Green)**
- A fading trail follows your index finger.
- **Long Smooth Trail** = Steady, precise movement.
- **Jagged Trail** = Jittery input (try moving slower or improving lighting).

### **Ripple Effect**
- A visible shockwave appears at your fingertip location whenever a **Left Click** is registered.

---

## 3. Gesture Library (Strict Mode)

This system ignores "loose" gestures. You must be precise.

### **1. Pointer Mode (Move Cursor)**
- **Pose**: Extend **Index** and **Middle** fingers together (closed "Peace" sign).
- **Rule**: Ring and Pinky fingers must be **FOLDED**.
- **Physics**: 
    - **Slow Movement**: High precision (drawing, selecting text).
    - **Fast Movement**: High acceleration (crossing screens).

### **2. Left Click**
- **Pose**: While in **Pointer Mode**, pinch your **Thumb** to your **Index Finger**.
- **Feedback**: A ripple effect appears. State changes to `COOLDOWN`.

### **3. Scroll Mode**
- **Pose**: Extend **Index**, **Middle**, and **Ring** fingers (3 fingers).
- **Action**: Move hand Up or Down to scroll the page.
    
### **4. Zoom Mode**
- **Pose**: Extend **Index** and **Pinky** fingers (Rock Sign 🤘).
- **Action**: Move hand Up (Zoom In) or Down (Zoom Out).

### **5. Safety / Idle**
- **Pose**: Open hand (5 fingers) or Fist.
- **Result**: System disengages. Cursor stops instantly. useful if you need to scratch your nose or type.

---

## 4. Technical "Under the Hood"

### **Non-Linear Sensitivity**
We don't map hand speed to mouse speed linearly. We use a **Power Curve** ($y = x^{1.5}$).
- Moving your hand **1cm** moves the mouse **10px** (Precision).
- Moving your hand **2cm** moves the mouse **50px** (Speed).
This allows both sniper-like accuracy and swift navigation without changing settings.

### **Active Region Mapping**
```text
[  Camera Frame  ]
[   [ ACT ]      ]  <-- Your hand lives here
[   [ REG ]      ]
[                ]
```
The system ignores the messy edges of the webcam. It focuses on the central 60% of the frame (the Active Region), effectively "zooming in" on your hand for better ergonomic range.

---

## 5. Tuning & Configuration

You can tweak the physics in `src/actions.py`:

| Variable | Default | Effect |
| :--- | :--- | :--- |
| `frame_margin` | `0.2` (20%) | Size of the Active Region. Higher = Smaller box (less arm movement). |
| `smoothing_alpha` | `0.1` | Smoothness. Lower (0.05) is smoother/laggier. Higher (0.5) is snappier/jittery. |
| `sensitivity_exponent` | `1.5` | The curve aggression. 1.0 is linear. 2.0 is extremely dynamic. |
| `speed_gain` | `15.0` | Overall base speed multiplier. |

---

## 6. Troubleshooting

- **"It won't click!"**: Ensure you are pinching Thumb+Index while keeping the Middle finger UP. If you fold the middle finger, you drop out of "Pointer Mode".
- **"Cursor is shaking"**: Low light is the enemy of Computer Vision. Turn on a lamp for rock-steady tracking.
- **"It's scrolling when I want to move"**: Your Ring finger is probably sticking up slightly. Curl it tight!
