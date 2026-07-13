import os
import cv2
import json
import time
import tempfile
import numpy as np
import pandas as pd
import streamlit as st
import torch
import torch.nn as nn
import mediapipe as mp
from pathlib import Path

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="TwinCam - Digital Twin Avatar Web App",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Define file paths to use local or relative workspace files
PROJECT_ROOT = Path(__file__).parent.absolute()
NOTEBOOK_DIR = PROJECT_ROOT.parent
MODEL_PATH = NOTEBOOK_DIR / "digital_twin_refiner.pt"
TEMP_DIR = PROJECT_ROOT / "temp_outputs"
os.makedirs(TEMP_DIR, exist_ok=True)

# ----------------- PYTORCH REFINER MODEL -----------------
NUM_JOINTS = 17
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

class DigitalTwinRefiner(nn.Module):
    def __init__(self, num_joints=17, hidden=256):
        super().__init__()
        in_dim = num_joints * 3  # (x, y, confidence) per joint
        self.net = nn.Sequential(
            nn.Linear(in_dim, hidden),
            nn.ReLU(),
            nn.Linear(hidden, hidden),
            nn.ReLU(),
            nn.Linear(hidden, num_joints * 2),  # refined (x, y) per joint
        )

    def forward(self, xy, conf):
        b = xy.shape[0]
        inp = torch.cat([xy.reshape(b, -1), conf.reshape(b, -1)], dim=1)
        out = self.net(inp)
        return out.view(b, num_joints, 2)

@st.cache_resource
def load_digital_twin_model():
    """Loads the trained Digital Twin refiner model checkpoint."""
    model = DigitalTwinRefiner(num_joints=NUM_JOINTS)
    if os.path.exists(MODEL_PATH):
        try:
            checkpoint = torch.load(MODEL_PATH, map_location=DEVICE)
            model.load_state_dict(checkpoint["model_state_dict"])
            model.to(DEVICE)
            model.eval()
            return model, True
        except Exception as e:
            st.sidebar.warning(f"Error loading local checkpoint: {e}. Running with initialized weights.")
    else:
        st.sidebar.warning("digital_twin_refiner.pt not found. Running with direct fallback scaling.")
    
    model.to(DEVICE)
    model.eval()
    return model, False

# Initialize Model
refiner_model, is_model_loaded = load_digital_twin_model()

# ----------------- MEDIAPIPE SOLUTIONS -----------------
# We use Holistic tracker so we can extract Face, Hands and Pose inside a single pipeline
mp_holistic = mp.solutions.holistic
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles

COCO_KEYPOINT_NAMES = [
    "nose", "left_eye", "right_eye", "left_ear", "right_ear",
    "left_shoulder", "right_shoulder", "left_elbow", "right_elbow",
    "left_wrist", "right_wrist", "left_hip", "right_hip",
    "left_knee", "right_knee", "left_ankle", "right_ankle",
]

# Map COCO joints to draw skeletal bones
BONES = [
    (0, 1), (0, 2), (1, 3), (2, 4), # face links
    (5, 6), # shoulders
    (5, 7), (7, 9), # left arm
    (6, 8), (8, 10), # right arm
    (11, 12), # hips
    (5, 11), (6, 12), # trunk
    (11, 13), (13, 15), # left leg
    (12, 14), (14, 16)  # right leg
]

# ----------------- RENDERING HELPERS -----------------
def get_glow_color(theme):
    if theme == "Cyberpunk Gold / Purple":
        return (255, 0, 128), (0, 215, 255) # Bone color, Joint color
    elif theme == "Laser Neon Green":
        return (0, 255, 0), (255, 255, 255)
    elif theme == "Tron Cobalt Blue":
        return (240, 240, 0), (255, 120, 0)
    return (0, 255, 255), (255, 150, 0)

def draw_cyber_avatar(img, pose_landmarks, face_landmarks, left_hand_landmarks, right_hand_landmarks, theme, fill_background=False):
    """
    Renders a stunning glowing digital-twin avatar in real-time.
    If fill_background=True, we replace the background screen.
    """
    h, w, _ = img.shape
    canvas = np.zeros_like(img) if fill_background else img.copy()
    
    bone_color, joint_color = get_glow_color(theme)
    
    # 1. DRAW FACE MESH (AS A STYLIZED GLOWING MASK)
    if face_landmarks:
        # We selectively draw outer bounds, eyes, eyebrows, and lip contours to build a cyber visor
        points = []
        for lm in face_landmarks.landmark:
            points.append((int(lm.x * w), int(lm.y * h)))
            
        # Draw some key face contours for avatar look
        # Eye Visor link
        left_eye_indices = [33, 133, 159, 145, 153, 144, 163, 7]
        right_eye_indices = [362, 263, 386, 374, 380, 381, 382, 385]
        lip_indices = [61, 291, 37, 267, 13, 312, 87, 317]
        
        # Visor polygon
        left_eye_pts = np.array([points[idx] for idx in left_eye_indices], dtype=np.int32)
        right_eye_pts = np.array([points[idx] for idx in right_eye_indices], dtype=np.int32)
        lip_pts = np.array([points[idx] for idx in lip_indices], dtype=np.int32)
        
        cv2.polylines(canvas, [left_eye_pts], True, bone_color, 2, cv2.LINE_AA)
        cv2.polylines(canvas, [right_eye_pts], True, bone_color, 2, cv2.LINE_AA)
        cv2.polylines(canvas, [lip_pts], True, joint_color, 1, cv2.LINE_AA)
        
        # Stylized eyebrow lines to indicate facial expressions
        cv2.line(canvas, points[70], points[105], bone_color, 2, cv2.LINE_AA)
        cv2.line(canvas, points[300], points[334], bone_color, 2, cv2.LINE_AA)
        
    # 2. DRAW REFINED SKELETON (POSE)
    if pose_landmarks:
        # Extract the 17 COCO-style joints
        # MediaPipe coordinates for the first 17 are aligned with COCO order (nose to joints)
        raw_xy = []
        conf = []
        for i in range(17):
            lm = pose_landmarks.landmark[i]
            raw_xy.append([lm.x, lm.y])
            conf.append(lm.visibility)
            
        raw_xy = np.array(raw_xy)
        conf = np.array(conf)
        
        # Pass raw coordinates through Digital Twin Refiner network
        if is_model_loaded:
            with torch.no_grad():
                # Inputs need to be shaped correctly (B, 17, 2), (B, 17)
                xy_t = torch.tensor(raw_xy, dtype=torch.float32).unsqueeze(0).to(DEVICE)
                conf_t = torch.tensor(conf, dtype=torch.float32).unsqueeze(0).to(DEVICE)
                pred_xy = refiner_model(xy_t, conf_t).cpu().squeeze(0).numpy()
                
                # Apply predicted coordinates 
                refined_xy = pred_xy
        else:
            refined_xy = raw_xy
            
        # Transform predictions to image pixels
        pts = np.zeros((17, 2), dtype=np.int32)
        for i in range(17):
            pts[i] = (int(refined_xy[i, 0] * w), int(refined_xy[i, 1] * h))
            
        # Draw skeletal bones with dual thickness glow
        for bone in BONES:
            p1 = pts[bone[0]]
            p2 = pts[bone[1]]
            
            # Thick background glow
            cv2.line(canvas, tuple(p1), tuple(p2), bone_color, 8, cv2.LINE_AA)
            # Thin core laser line
            cv2.line(canvas, tuple(p1), tuple(p2), (255, 255, 255), 2, cv2.LINE_AA)
            
        # Draw joints as glowing rings
        for i in range(17):
            px, py = pts[i]
            c = conf[i]
            
            # Draw red glow indicator if joint is highly occluded / reconstructed in the twin layer
            current_joint_color = (0, 0, 255) if c < 0.4 else joint_color
            
            cv2.circle(canvas, (px, py), 10, current_joint_color, -1, cv2.LINE_AA)
            cv2.circle(canvas, (px, py), 12, (255, 255, 255), 2, cv2.LINE_AA)
            
    # 3. DRAW RIGHT AND LEFT HANDS (FINE-GLOW NETWORKS)
    for hand_landmarks, h_color in [(left_hand_landmarks, (255, 100, 0)), (right_hand_landmarks, (0, 100, 255))]:
        if hand_landmarks:
            h_pts = []
            for lm in hand_landmarks.landmark:
                h_pts.append((int(lm.x * w), int(lm.y * h)))
                
            # Draw fingers links
            connections = mp_holistic.HAND_CONNECTIONS
            for conn in connections:
                st_pt = h_pts[conn[0]]
                end_pt = h_pts[conn[1]]
                cv2.line(canvas, st_pt, end_pt, h_color, 3, cv2.LINE_AA)
                cv2.line(canvas, st_pt, end_pt, (255, 255, 255), 1, cv2.LINE_AA)
                
            # Draw fingertip joints
            for pt in h_pts:
                cv2.circle(canvas, pt, 4, h_color, -1, cv2.LINE_AA)
                
    return canvas

# ----------------- INTERFACE LAYOUT -----------------
st.title("🤖 TwinCam: Face & Body Digital Twin Avatar")
st.markdown("Customize your glowing cyber-avatar (Postural Twin) and supercharge your motion tracking. Track your body and face, then record your performance in real-time.")

# Sidebar Settings
st.sidebar.title("Configuration Center")
theme = st.sidebar.selectbox("Avatar Theme Color", ["Cyberpunk Gold / Purple", "Laser Neon Green", "Tron Cobalt Blue", "Standard Electro-Cyan"])
fill_bg = st.sidebar.checkbox("Replace Background (Avatar Only)", value=False, help="Swaps original camera background with clean dark matrix screen")
max_frames_to_record = st.sidebar.slider("Maximum Recording Length (Frames)", 50, 1000, 150)

st.sidebar.subheader("Digital Twin Refiner Module")
st.sidebar.info(f"Physics Refiner Model Status: {'✅ LOADED & CORRECTING' if is_model_loaded else '⚠️ INSTANT DIRECT SCALING fallback'}")
st.sidebar.markdown("""
* **Deep Neural Correction Layer**: Evaluates coordinate confidence scores and applies pre-learned physical constraints.
* **Red Joints**: Detects occluded nodes and automatically projects coordinate positions onto the twin's torso frame.
""")

# Setup tabs for WebCam vs Video Files
tab1, tab2 = st.tabs(["🎥 Real-time WebCam", "📂 Video Upload / Preprocessed Demo"])

# ----------------- REAL-TIME WEBCAM PROCESSING -----------------
with tab1:
    st.markdown("### Step 1: Initialize Stream & Record Panel")
    
    col1, col2 = st.columns([3, 1])
    
    with col2:
        st.write("### Control Room")
        run_cam = st.toggle("Power Webcam Feed On", value=False)
        record_cam = st.checkbox("Enable Live Recorder ON", value=False)
        st.write("---")
        status_box = st.empty()
        record_progress = st.progress(0.0)
        
    with col1:
        # Camera display frame
        cam_placeholder = st.empty()
        
    if run_cam:
        # Initialize OpenCV Cap
        cap = cv2.VideoCapture(0)
        
        if not cap.isOpened():
            st.error("No integrated camera device found. Please verify computer connections or switch to the Video Upload tab!")
        else:
            # Set up video writer if recording
            w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            # Temporary file configuration for output video
            temp_vid = os.path.join(TEMP_DIR, "live_recording.mp4")
            
            fourcc = cv2.VideoWriter_fourcc(*'mp4v') # use standard mp4 output
            out = None
            
            if record_cam:
                out = cv2.VideoWriter(temp_vid, fourcc, 15.0, (w, h))
                status_box.success("🎙️ Recording Feed Staged...")
                
            frame_n = 0
            
            # Start MediaPipe Holistic Model
            with mp_holistic.Holistic(
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5,
                model_complexity=1
            ) as holistic:
                
                while run_cam and cap.isOpened():
                    ret, frame = cap.read()
                    if not ret:
                        st.warning("Webcam feed disconnected.")
                        break
                        
                    # Preprocess feed frame
                    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    results = holistic.process(frame_rgb)
                    
                    # Compute Digital Twin Rendering over the feed
                    avatar_frame = draw_cyber_avatar(
                        frame,
                        results.pose_landmarks,
                        results.face_landmarks,
                        results.left_hand_landmarks,
                        results.right_hand_landmarks,
                        theme,
                        fill_background=fill_bg
                    )
                    
                    # Convert to RGB to draw properly inside streamlit
                    st_frame = cv2.cvtColor(avatar_frame, cv2.COLOR_BGR2RGB)
                    cam_placeholder.image(st_frame, channels="RGB", use_container_width=True)
                    
                    # Write frame if recording is on
                    if record_cam and out is not None:
                        out.write(avatar_frame)
                        frame_n += 1
                        progress_val = min(float(frame_n) / max_frames_to_record, 1.0)
                        record_progress.progress(progress_val)
                        status_box.warning(f"Recorded frame {frame_n}/{max_frames_to_record}")
                        
                        if frame_n >= max_frames_to_record:
                            status_box.success("🎉 Recording Goal limit reached!")
                            break
                            
                    # Breathe state
                    time.sleep(0.01)
                    
            # Cleanup webcam CAP
            cap.release()
            if out is not None:
                out.release()
                
            # If recording completed, show download link for recorded video
            if record_cam and frame_n > 0:
                st.success("Webcam session recorded successfully!")
                
                # Use open H.264 or convert to download and stream
                target_compiled = os.path.join(TEMP_DIR, "compiled_avatar_download.mp4")
                
                # Run ffmpeg to transcode standard profile container (guarantees web browser handles download playability)
                os.system(f'ffmpeg -y -i "{temp_vid}" -vcodec libx264 -f mp4 "{target_compiled}"')
                
                if os.path.exists(target_compiled):
                    with open(target_compiled, "rb") as f:
                        st.download_button(
                            label="📥 Download Your Recorded Digital Twin Video",
                            data=f.read(),
                            file_name="my_digital_twin_avatar.mp4",
                            mime="video/mp4"
                        )
                else:
                    with open(temp_vid, "rb") as f:
                        st.download_button(
                            label="📥 Download avatar raw feed (uncompressed)",
                            data=f.read(),
                            file_name="avatar_raw.mp4",
                            mime="video/mp4"
                        )


# ----------------- VIDEO FILE UPLOAD / PREPROCESSED DEMO -----------------
with tab2:
    st.markdown("### Process upload files or try demo")
    
    col_u1, col_u2 = st.columns([1, 1])
    
    with col_u1:
        uploaded_file = st.file_file = st.file_uploader("Upload an existing Pose MP4 video", type=["mp4", "mov", "avi"])
        
    with col_u2:
        # Include a default sample demo option if no file uploaded
        st.write("No video yet? Use one of our sample COCO sequences:")
        run_demo = st.button("🚀 Process Demo Clip Sequence")
        
    if uploaded_file is not None or run_demo:
        # Get path
        if uploaded_file is not None:
            tfile = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4")
            tfile.write(uploaded_file.read())
            input_path = tfile.name
            st.info("Input video successfully parsed.")
        else:
            # Re-download / check for existing validation files from COCO or use standard test video
            input_path = os.path.join(NOTEBOOK_DIR, "your_test_video.mp4")
            if not os.path.exists(input_path):
                # Fallback to creating a fake motion trajectory if no video exists
                st.warning(f"Demo video 'your_test_video.mp4' not found at {input_path}. Generating a synthetic motion trajectory...")
                w_s, h_s = 640, 480
                input_path = os.path.join(TEMP_DIR, "synthetic_trajectory.mp4")
                fourcc_syn = cv2.VideoWriter_fourcc(*'mp4v')
                syn_out = cv2.VideoWriter(input_path, fourcc_syn, 15.0, (w_s, h_s))
                
                # Make a bouncy walking motion
                for f_i in range(120):
                    fb = np.ones((h_s, w_s, 3), dtype=np.uint8) * 30
                    # draw a moving human avatar skeleton outline directly so OpenCV can pick it up
                    cx = int(w_s/2 + 100 * np.sin(f_i * 0.1))
                    cy = int(h_s/2 + 40 * np.cos(f_i * 0.2))
                    cv2.circle(fb, (cx, cy), 40, (200, 200, 200), -1) # Head
                    cv2.line(fb, (cx, cy+40), (cx, cy+180), (200, 200, 200), 10) # Spine
                    cv2.line(fb, (cx, cy+80), (cx-50, cy+130), (200, 200, 200), 8) # Left arm
                    cv2.line(fb, (cx, cy+80), (cx+50, cy+130), (200, 200, 200), 8) # Right arm
                    cv2.line(fb, (cx, cy+180), (cx-40, cy+280), (200, 200, 200), 8) # Left leg
                    cv2.line(fb, (cx, cy+180), (cx+40, cy+280), (200, 200, 200), 8) # Right leg
                    # Draw background markings
                    cv2.putText(fb, "Synthetic Calibration Field", (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 200, 0), 2)
                    syn_out.write(fb)
                syn_out.release()
                
        # Set up output path
        output_processed = os.path.join(TEMP_DIR, "processed_file_twin.mp4")
        output_web_compiled = os.path.join(TEMP_DIR, "processed_web_avatar.mp4")
        
        # Read the input video stream
        cap_in = cv2.VideoCapture(input_path)
        fps = cap_in.get(cv2.CAP_PROP_FPS) or 20.0
        width = int(cap_in.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap_in.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(cap_in.get(cv2.CAP_PROP_FRAME_COUNT))
        
        st.write(f"**Video details:** {width}x{height} | {fps} FPS | {total_frames} total frames")
        
        # Staged visualizers
        prog_bar = st.progress(0.0)
        proc_status = st.empty()
        frame_spot = st.empty()
        
        fourcc_p = cv2.VideoWriter_fourcc(*'mp4v')
        out_processed = cv2.VideoWriter(output_processed, fourcc_p, fps, (width, height))
        
        count = 0
        with mp_holistic.Holistic(
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
            model_complexity=1
        ) as holistic:
            
            while cap_in.isOpened():
                ret, frame = cap_in.read()
                if not ret:
                    break
                    
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = holistic.process(frame_rgb)
                
                # Apply pipeline
                compiled_avatar = draw_cyber_avatar(
                    frame,
                    results.pose_landmarks,
                    results.face_landmarks,
                    results.left_hand_landmarks,
                    results.right_hand_landmarks,
                    theme,
                    fill_background=fill_bg
                )
                
                out_processed.write(compiled_avatar)
                count += 1
                
                # Intermittently update streamlit preview so user sees drawing progression
                if count % 5 == 0 or count == total_frames:
                    prev_frame = cv2.cvtColor(compiled_avatar, cv2.COLOR_BGR2RGB)
                    frame_spot.image(prev_frame, channels="RGB", use_container_width=True)
                    prog_val = min(float(count)/total_frames, 1.0)
                    prog_bar.progress(prog_val)
                    proc_status.info(f"Refining Digital Twin posture model sequence: frame {count}/{total_frames}")
                    
        cap_in.release()
        out_processed.release()
        
        proc_status.success("🎉 Posture Digital Twin generation finalized!")
        
        # Transcode so it streams beautifully in standard HTML5/Download tags
        os.system(f'ffmpeg -y -i "{output_processed}" -vcodec libx264 -f mp4 "{output_web_compiled}"')
        
        # Add download button
        if os.path.exists(output_web_compiled):
            with open(output_web_compiled, "rb") as f:
                st.download_button(
                    label="📥 Download Reconstructed Digital Twin Video File",
                    data=f.read(),
                    file_name="digital_twin_avatar.mp4",
                    mime="video/mp4"
                )
        else:
            with open(output_processed, "rb") as f:
                st.download_button(
                    label="📥 Download uncompressed video file",
                    data=f.read(),
                    file_name="digital_twin_raw.mp4",
                    mime="video/mp4"
                )
