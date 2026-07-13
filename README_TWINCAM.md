# TwinCam: Face & Body Digital Twin Avatar Web Application

TwinCam is an immersive computer vision web application built with **Streamlit**, **MediaPipe**, **OpenCV**, and **PyTorch**. It utilizes real-time posture tracking models paired with specialized anatomical segment correction layers to create a **physics-coherent digital twin** of a user's face, body, and hands, allowing you to overlay stylized cybernetic avatars directly into your physical environment.

---

## 🚀 Key Features

* **Real-time Face, Hand, and Pose Integration**: Utilizing MediaPipe's single Holistic tracker pipeline to maintain stable coordinate tracking points.
* **Physics-Coherent Neural Refiner**: Integrates the trained `digital_twin_refiner.pt` model weights automatically. When a bone length drifts or gets occluded, the deep learning network resolves structural coordinates to maintain anatomical accuracy.
* **Real-time Avatar Customization**: 
  - **Sleek Cyber-Themes**: Choose from Tron Cobalt Blue, Laser Neon Green, Cyberpunk Gold/Purple, or Electro-Cyan glowing themes.
  - **Reconstructed Mask Visor**: Draws stylized facial visors indicating eyebrows, smile/mouth motion, and eye tracking.
  - **Fine-Glow Hand Networks**: Track finger movements with separate customized glowing neon pipelines.
* **Intelligent Background Isolation**: Toggling "Replace Background" isolates the avatar, blacking out the surrounding physical environment with a futuristic tech canvas.
* **Live Recording & Dynamic Download**: Record camera sessions as compressed MP4 clips that are automatically transcoded (H.264 profile) and made instantly downloadable within the Streamlit UI!

---

## 🛠️ Step-by-Step Launch

### 1. Launch using Shortcut Launchers (Recommended)
* **Windows**: Double-click `run_twincam.bat` in the root workspace.
* **macOS/Linux**: Shell run `bash run_twincam.sh` (ensure execute permissions are set: `chmod +x run_twincam.sh`).

### 2. Manual Terminal Launch
Execute standard commands in your active virtual environment:
```bash
# Verify venv is active and run Streamlit
streamlit run twincam_app.py
```

---

## 📊 How It Works: The Pipeline

```
[Webcam Frame/Upload Video]
          │
          ▼
[MediaPipe Holistic Tracker] ────► [Face & Hands Landmark Map]
          │                                  │
          ▼                                  ▼
[17 Pose Keypoint Coordinates]      [Stylized Cyber Visor]
          │                                  │
          ▼                                  ▼
[DigitalTwinRefiner Neural Net]      [Dynamic Skin/Hand Node]
          │                                  │
          ▼                                  ▼
 [Enforced Joint Correction]   ◄─────────────┘
          │
          ▼
[Merged Neon Avatar Overlay] ────► [OpenCV VideoWriter Frame Write]
          │                                  │
          ▼                                  ▼
 [Toggled Background Swap]           [FFmpeg Web Transcoding]
          │                                  │
          ▼                                  ▼
 [Integrated UI stream display]      [Compressed .MP4 Download button]
```

---

## 📹 Recording & Video Troubleshooting

* **FFmpeg Installation**: The app uses the fast, standard `ffmpeg` utility command to compress and transcode recorded streams to the H.264 video format. This makes the download output compatible with all web players and mobile devices.
* **No Camera Found?**: If your host doesn't have an active webcam connection, navigate to **Tab 2 (Video Upload)** to try our synthetic movement generator, or upload any pre-existing pose video file to run processing offline!

Enjoy your motion capture Digital Twin! 🤖🚀
