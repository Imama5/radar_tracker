"""
File: main.py
Decripton: contains the main function which calls other data association functions.

author: Imama Ushama
"""

#Libraries
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import config as cfg
import dataAssociation as DA
import json
import matplotlib.pyplot as plt
import math
import pymap3d as pm
import sys


def convert_file_to_local(input_path, output_path):
  # Load data from the input JSON file
  with open(input_path, "r", encoding="utf-8") as f:
    data = json.load(f)

  if not data:
    print("The input file is empty.")
    return

  # 2. Set the local origin (0, 0, 0) using the first point
  lat0 = data[0]["latitude"]
  lon0 = data[0]["longitude"]
  alt0 = data[0]["altitude"]
  
  #t0 = datetime.fromisoformat(data[0]["timestamp"])
  t0 = datetime.fromisoformat(data[0]["timestamp"].replace("Z", "+00:00"))
 

  # 3. Convert each point to local ENU (East, North, Up in meters)
  local_data = []
  for point in data:
    east, north, up = pm.geodetic2enu(
        point["latitude"], point["longitude"], point["altitude"], lat0, lon0, alt0
    )

     # Elapsed time in seconds relative to t0
    #t = datetime.fromisoformat(point["timestamp"])
    t = datetime.fromisoformat(point["timestamp"].replace("Z", "+00:00"))
    
    elapsed_sec = (t - t0).total_seconds()

    local_data.append({
        "id": point["id"],
        "timestamp": point["timestamp"],
        "latitude": point["latitude"],
        "longitude": point["longitude"],
        "altitude": point["altitude"],
        "x_east_m": east,
        "y_north_m": north,
        "z_up_m": up,
        "time_s": elapsed_sec,
    })

  # 4. Save the converted data to the output JSON file
  with open(output_path, "w", encoding="utf-8") as f:
    json.dump(local_data, f, indent=4)

  print(f"Converted {len(local_data)} points and saved to {output_path}")


'''
Function: Plot function
Description: Unused, used a debug for viewing the data in local coordiantes.
'''

def plot_local_coords(input_path):
  with open(input_path, "r", encoding="utf-8") as f:
    data = json.load(f)

  x = [p["x_east_m"] for p in data]
  y = [p["y_north_m"] for p in data]
  z = [p["z_up_m"] for p in data]
  ids = [p["id"] for p in data]

  fig = plt.figure(figsize=(12, 5))

  # --- Plot 1: 2D Top-Down View (East vs North) ---
  ax1 = fig.add_subplot(1, 2, 1)
  ax1.scatter(x, y, c="blue", s=50, zorder=3)
  ax1.scatter(x[0], y[0], c="red", s=100, label="Origin (ID 1)", zorder=4)

  # Label each point with its ID
  for i, point_id in enumerate(ids):
    ax1.annotate(
        f"ID {point_id}",
        (x[i], y[i]),
        textcoords="offset points",
        xytext=(6, 6),
        fontsize=8,
    )

  ax1.set_title("2D Top-Down View (ENU)")
  ax1.set_xlabel("East (m)")
  ax1.set_ylabel("North (m)")
  ax1.grid(True, linestyle="--", alpha=0.6)
  ax1.axis("equal")  # Keeps scale 1:1 so distances aren't distorted
  ax1.legend()

  # --- Plot 2: 3D View (East, North, Up) ---
  ax2 = fig.add_subplot(1, 2, 2, projection="3d")
  ax2.scatter(x, y, z, c="blue", s=50)
  ax2.scatter(x[0], y[0], z[0], c="red", s=100, label="Origin")

  for i, point_id in enumerate(ids):
    ax2.text(x[i], y[i], z[i], f"  {point_id}", fontsize=8)

  ax2.set_title("3D Local Coordinates (ENU)")
  ax2.set_xlabel("East (m)")
  ax2.set_ylabel("North (m)")
  ax2.set_zlabel("Up / Alt (m)")
  ax2.legend()

  plt.tight_layout()
  plt.show()
  
  
"""
Cut every track to 10HZ

"""
def data_segmenting(input_file_path,
                    Hz=cfg.HZ,
                    cadence_window=cfg.CADENCE_WINDOW,
                    duplicate_weight=cfg.DUPLICATE_WEIGHT,):
    
  with open(input_file_path, "r", encoding="utf-8") as file:
    data = json.load(file)

  if not data:
    print("The input file is empty.")
    return {}

    
  # Group points into 0.1s bins: key = frame index (0, 1, 2, ...)
  segmented_frames = {}
  frames = defaultdict(list)
  DT=1/Hz
  #if there is a duplicate data in the next timing. 
  jitter_threshold=2*DT 
  
  last_seen = {}

  for point in sorted(data, key=lambda p: p["time_s"]):
    
    t = point["time_s"]
    
    # Removing data that is out of normal sampling time.
    t_frac = t % 1.0
    if min(t_frac, 1.0 - t_frac) > cadence_window:
        continue
    
    coord = (
            round(point["x_east_m"], 6),
            round(point["y_north_m"], 6),
            round(point["z_up_m"], 6),
        )
    
    #checking for duplicated data, sometimes sensors can give them
    if coord in last_seen and (t - last_seen[coord]) <= jitter_threshold:
        is_duplicate = True
        weight = duplicate_weight
    else:
        is_duplicate = False
        weight = 1.0 
        
    last_seen[coord] = t

    point = dict(point)
    point["is_duplicate"] = is_duplicate
    point["weight"] = weight
    
        
    # 3. Group directly into chronologically ordered frame dict
    frame_time = round(round(t / DT) * DT, 3)
    #frame_time=math.floor(point["time_s"] / DT)
    segmented_frames.setdefault(frame_time, []).append(point)

  return segmented_frames
    
#plot

def plot_tracks(history, raw_frames):
    fig = plt.figure(figsize=(12, 5))

    # Collect raw detections for background scatter
    raw_x, raw_y, raw_z = [], [], []
    for dets in raw_frames.values():
        for p in dets:
            raw_x.append(p["x_east_m"])
            raw_y.append(p["y_north_m"])
            raw_z.append(p["z_up_m"])

    # 2D Top-Down
    ax1 = fig.add_subplot(1, 2, 1)
    ax1.scatter(raw_x, raw_y, c="gray", s=10, alpha=0.35, label="Raw detections")
    for tid, pts in history.items():
        xs = [p["x"] for p in pts]
        ys = [p["y"] for p in pts]
        ax1.plot(xs, ys, linewidth=2, label=f"Track {tid}")
    ax1.set_title("2D Confirmed Tracks (ENU)")
    ax1.set_xlabel("East (m)")
    ax1.set_ylabel("North (m)")
    ax1.axis("equal")
    ax1.grid(True, linestyle="--", alpha=0.6)
    ax1.legend()

    # 3D View
    ax2 = fig.add_subplot(1, 2, 2, projection="3d")
    ax2.scatter(raw_x, raw_y, raw_z, c="gray", s=8, alpha=0.25, label="Raw detections")
    for tid, pts in history.items():
        xs = [p["x"] for p in pts]
        ys = [p["y"] for p in pts]
        zs = [p["z"] for p in pts]
        ax2.plot(xs, ys, zs, linewidth=2, label=f"Track {tid}")
    ax2.set_title("3D Confirmed Tracks (ENU)")
    ax2.set_xlabel("East (m)")
    ax2.set_ylabel("North (m)")
    ax2.set_zlabel("Up (m)")
    ax2.legend()

    plt.tight_layout()
    plt.show()

def save_tracks_to_json(confirmed_tracks, output_path):
    output = []

    for idx, track in enumerate(confirmed_tracks, start=1):
        raw_points = track["points"]
        plot_ids = [p["id"] for p in raw_points]

        points_out = []
        speeds = []
        headings = []

        for i, p in enumerate(raw_points):
            if i == 0:
                speed_mps = None
                heading_deg = None
            else:
                prev = raw_points[i - 1]
                dt = p["time_s"] - prev["time_s"]
                dx = p["x_east_m"] - prev["x_east_m"]
                dy = p["y_north_m"] - prev["y_north_m"]

                if dt > 0:
                    speed_mps = round(math.hypot(dx, dy) / dt, 2)
                    # Heading: 0 = North (+y), 90 = East (+x), range [0, 360)
                    heading_deg = round((math.degrees(math.atan2(dx, dy)) + 360) % 360, 1)
                    speeds.append(speed_mps)
                    headings.append(heading_deg)
                else:
                    speed_mps = None
                    heading_deg = None

            points_out.append({
                "plot_id": p["id"],
                "timestamp": p["timestamp"],
                "latitude": p["latitude"],
                "longitude": p["longitude"],
                "altitude": p["altitude"],
                "speed_mps": speed_mps,
                "heading_deg": heading_deg,
            })

        avg_speed = round(sum(speeds) / len(speeds), 2) if speeds else None

        # Circular mean for heading so 359° and 1° average to 0° (not 180°)
        if headings:
            sin_sum = sum(math.sin(math.radians(h)) for h in headings)
            cos_sum = sum(math.cos(math.radians(h)) for h in headings)
            avg_heading = round((math.degrees(math.atan2(sin_sum, cos_sum)) + 360) % 360, 1)
        else:
            avg_heading = None

        output.append({
            "track_id": f"T{idx}",
            "plot_ids": plot_ids,
            "average_speed_mps": avg_speed,
            "average_heading_deg": avg_heading,
            "points": points_out,
        })

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)

    print(f"Saved {len(output)} tracks to {output_path}")






def run_tracker(input_path, tracks_output_path, show_plot=True):
    current_dir = Path(__file__).resolve().parent
    
    local_coords=current_dir.parent/"resources"/"debug_local_coords.json"
    #not allowed but it was a fast step that i use to look into the data. 
    
    convert_file_to_local(input_filename,local_coords)
    #plot_local_coords(local_coords) #To be used for plotting only. 
    
    segmented_frames=data_segmenting(local_coords)

    #Clustering can be done here at the beginning if there are clusters present. .     
    
    all_confirmed={}
    tracks = []
    next_id = 0
    max_speed_threshold=cfg.MAX_SPEED #TODO: to be tuned
    track_history = defaultdict(list)
    
    for frame_time, detections in segmented_frames.items():
        one_frame = {frame_time: detections}
        tracks, next_id , is_first_frame= DA.prediction(one_frame, tracks, next_id)
        
        #tracks contain the prediciton now        
        #tracks: gets back a list (structure) of  #"track_id",    "x",    "P",  "last_time" (prev_time) 
        #"hits", "missed_ticks"
        
        if is_first_frame:
            continue
        
        #Gating
        matched, unmatched_tracks, unmatched_detections=DA.track_association(tracks, detections, max_speed_threshold, 
                                                                             use_mahalanobis=cfg.USE_MAHALANOBIS,
                                                                             maha_threshold=cfg.MAHA_THRESHOLD,)
        
        #Kalman update of tracks
        tracks, next_id = DA.update_tracks(tracks, detections, matched, unmatched_tracks, unmatched_detections, next_id)
    
        
        for track in tracks:
            if track["confirmed"]:
                tid = track["track_id"]
                all_confirmed[tid] = track
                track_history[tid].append({
                    "time_s": frame_time,
                    "x": track["x"][0],
                    "y": track["x"][1],
                    "z": track["x"][2],
                    "vx": track["x"][3],
                    "vy": track["x"][4],
                    "vz": track["x"][5],
                    "missed_ticks": track["missed_ticks"],
                })
            
        
    print(f"Total confirmed tracks created: {len(track_history)}")
    for tid, pts in track_history.items():
        print(f"  Track {tid}: {len(pts)} frames (t={pts[0]['time_s']}s to {pts[-1]['time_s']}s)")
    
    
    save_tracks_to_json(list(all_confirmed.values()), tracks_output_path)

    if (show_plot):    
        plot_tracks(track_history, segmented_frames)
    

if __name__ == "__main__":
    
    if len(sys.argv) == 3:
        input_filename = Path(sys.argv[1])
        tracks_output_path = Path(sys.argv[2])
        
    else:
        # Fallback if you run main.py directly without arguments
        current_dir = Path(__file__).resolve().parent
        input_filename = current_dir.parent / "resources" / "plots.json"
        tracks_output_path = current_dir.parent / "resources" / "tracks.json"

    
    run_tracker(input_filename, tracks_output_path, cfg.SHOW_PLOTS)


    

