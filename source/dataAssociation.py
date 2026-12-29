"""
File: dataAssociation.py
Description: Algorithms that aid in creating tracks, following them and filtering them are here.
Author: imama ushama
"""

import numpy as np
from scipy.optimize import linear_sum_assignment
import config as cfg



# Kalman Variables created here
def make_F(dt):
    """6x6 Constant-Velocity state transition matrix for elapsed time dt."""
    F = np.eye(6)
    F[0, 3] = dt
    F[1, 4] = dt
    F[2, 5] = dt
    return F


def make_Q(dt, accel_std=cfg.ACCEL_STD):
    """6x6 white-noise acceleration process covariance matrix."""
    q = accel_std ** 2
    dt2 = dt ** 2
    dt3 = dt ** 3
    dt4 = dt ** 4

    Q = np.zeros((6, 6))
    for i in range(3):
        Q[i, i] = 0.25 * dt4 * q
        Q[i, i + 3] = 0.5 * dt3 * q
        Q[i + 3, i] = 0.5 * dt3 * q
        Q[i + 3, i + 3] = dt2 * q
    return Q

def make_H():
    #only the positions are measured, so H explicityl resembles them.
    # 3 by 6 matrix because we don't get the velocity values. 
    H=np.zeros((3,6))
    H[0][0]=1
    H[1][1]=1
    H[2][2]=1
    
    return H

def make_R(std_vel=cfg.POS_STD):
    #covariance of the sensors
    #depends on the sensor values (either given by data sheet of the hardware)
    #or experimental values. Depends on z.
    
    variance=std_vel**2
    R=np.eye(3)*variance        
    return R
'''
Function: create_track()
Descripton: creates tracks (empty ones) with the correct structure.

'''


def create_track(track_id, point):
    """Initialize a new track from a detection dictionary."""
    x = np.array([
        point["x_east_m"],
        point["y_north_m"],
        point["z_up_m"],
        0.0,  # initial vx (unknown)
        0.0,  # initial vy (unknown)
        0.0,  # initial vz (unknown)
    ], dtype=float)

    # Small variance on position, large variance on unknown velocity
    P = np.diag([cfg.INIT_POS_VAR, cfg.INIT_POS_VAR, cfg.INIT_POS_VAR, 
                 cfg.INIT_VEL_VAR, cfg.INIT_VEL_VAR, cfg.INIT_VEL_VAR])

    return {
        "track_id": track_id,
        "x": x,
        "P": P,
        "last_time": point["time_s"],
        "last_update_time": point["time_s"],
        "hits": 1,
        "age": 1,
        "missed_ticks": 0,
        "confirmed": False,
        "points": [point],
    }

'''
Function: prediction()
Description: predicts the next step using constant velocity model (other models
can be used if needed). 

Runs the prediction step for a single segmented frame dict:
    frame_dict = {frame_time: [point1, point2, ...]}

Handles:
  - First round (when tracks is empty/None): initializes tracks.
  - Later rounds: predicts each existing track forward using its own dt.

'''
def prediction(frame_dict, tracks=None, next_id=0, accel_std=cfg.ACCEL_STD):

    if tracks is None:
        tracks = []

    # Extract the frame timestamp and list of detections
    frame_time, detections = next(iter(frame_dict.items()))

    # First round: no existing tracks yet, so create one per detection
    if len(tracks) == 0:
        for point in detections:
            tracks.append(create_track(next_id, point))
            next_id += 1
        return tracks, next_id, True # True = first frame initialized

    # Subsequent rounds: predict every active track forward to frame_time
    for track in tracks:
        dt = frame_time - track["last_time"]
        if dt < 0:
            continue

        F = make_F(dt)
        Q = make_Q(dt, accel_std=accel_std)

        # Kalman Filter Prediction equations
        # using constant velocity model
        # TODO: Explore the possiblity of CA model
        track["x"] = F @ track["x"]
        track["P"] = F @ track["P"] @ F.T + Q
        track["last_time"] = frame_time
        
    return tracks, next_id, False



'''
Function: track_association()

Defintion: Gating + Hungarian Algo for associting tracks
Build cost matrix for comparing all tracks (prediction vs detetion)
Compute euclidean or mahalanobis distance and keep a threshold for as invalid for invalid pairs
'''
def track_association(tracks, detections, max_speed=cfg.MAX_SPEED, 
                      use_mahalanobis=cfg.USE_MAHALANOBIS, 
                      maha_threshold=cfg.MAHA_THRESHOLD):
    
    if len(tracks) ==0:
        
        #Get rid of first zero values tracks.
        matched =[]
        unmatched_tracks=[]
        unmatched_detections=list(range(len(detections)))
        return matched ,unmatched_tracks, unmatched_detections
    
    if len(detections)==0:
        # need to coast with previous tracks due to no measurements
        matched=[]
        unmatched_tracks=list(range(len(tracks)))
        unmatched_detections=[]
        return matched ,unmatched_tracks, unmatched_detections
    
    num_tracks=len(tracks)    
    num_detections=len(detections)    
    BIG_COST=1e9
    
    H = make_H()
    R_basic = make_R()
    
    #cost_matrix=np.zeros((num_tracks,num_detections))
    cost_matrix=np.full((num_tracks, num_detections), BIG_COST, dtype=float)
    
    for track_idx, track in enumerate(tracks): 
        predicted_position=track["x"][0:3] 
        x = track["x"]
        P = track["P"]
        
        if "last_update_time" in track:
            last_meas_time = track["last_update_time"] #to be updated once a match is made
        else:
            last_meas_time = track["last_time"]
        
        for detection_idx, detection in enumerate(detections):
            z=np.array([detection["x_east_m"], detection["y_north_m"], detection["z_up_m"]], dtype=float)
            #z = measured values
            dist=np.linalg.norm(predicted_position-z)
            
            #Gating 
            if use_mahalanobis:
                if "weight" in detection:
                    weight = detection["weight"]
                else:
                    weight = 1.0

                R = R_basic / weight
                y = z - H @ x
                S = H @ P @ H.T + R

                # Mahalanobis distance: sqrt(y^T * S^-1 * y)
                maha_dist = float(np.sqrt(y.T @ np.linalg.inv(S) @ y))

                if maha_dist <= maha_threshold:
                    cost_matrix[track_idx][detection_idx] = maha_dist
            
            else:    
                dt=max(detection["time_s"]-last_meas_time, 1e-3)            
                max_allowed_distance=max_speed*dt            
                if dist<=max_allowed_distance:
                    cost_matrix[track_idx][detection_idx]=dist
            
            
        
    #Hungarian algo for tracking
    
    row_indices, col_indices = linear_sum_assignment(cost_matrix)
    matched=[]
    matched_track_set=[]
    matched_detection_set=[]
    
    
    for track_idx, detection_idx in zip(row_indices,col_indices):
        if cost_matrix[track_idx][detection_idx]< BIG_COST:
            matched.append((track_idx,detection_idx))
            matched_track_set.append(track_idx)
            matched_detection_set.append(detection_idx)
            
        
    unmatched_tracks=[]
    unmatched_detections=[]    
    for i in range(num_tracks):
        if i not in matched_track_set:
            unmatched_tracks.append(i)
            
    for i in range(num_detections):
        if i not in matched_detection_set:
            unmatched_detections.append(i)
    
    
    return matched, unmatched_tracks, unmatched_detections
     
        
    
''' 
Function: update_tracks()
Definition: Run the update part of Kalman Filter. 
Removing dead tracks, matched and unmatched tracks.

'''
def update_tracks(tracks, detections, matched, unmatched_tracks, unmatched_detections, next_id,
                  min_hits=cfg.MIN_HITS,               # minumber of hits to create a track
                  init_window=cfg.INIT_WINDOW,
                  max_missed_tentative=cfg.MAX_MISSED_TENTATIVE,  # kill stray clutter quickly
                  max_missed_confirmed=cfg.MAX_MISSED_CONFIRMED  # let real targets survive dropped ticks
                  ):
    # Matched tracks: update KF + update last_update_time
    
    H=make_H()
    R_basic=make_R()
    
    
    for track_idx, det_idx in matched:
        track = tracks[track_idx]
        det = detections[det_idx]

        # Run Kalman Filter measurement update here
        #TODO: move it in a function so that EKF or UKF can be chosen/built 
        
        
        P=track["P"]
        x=track["x"]
        z=np.array([
        det["x_east_m"],
        det["y_north_m"],
        det["z_up_m"]],dtype=float)
        
        #To give less importance to duplicates
        if "weight" in det:
            weight = det["weight"]
        else:
            weight = 1.0
            
        R=R_basic/weight
        
        S=H @ P @ H.T + R
        K = P @ H.T @ np.linalg.inv(S)        
        x = x + K @ (z - H @ x)        
        I=len(x)        
        P = (np.eye(I) - K @ H) @ P
        

        track["x"]=x
        track["P"]=P
        track["last_update_time"] = det["time_s"]  
        track["hits"] += 1
        track["missed_ticks"] = 0
        track["age"] += 1
        track["points"].append(det)
        
        if not track["confirmed"] and track["hits"] >= min_hits and track["age"] <= init_window:
            track["confirmed"] = True

    # Unmatched tracks: coast only (no need to update last update time)
    for track_idx in unmatched_tracks:
        tracks[track_idx]["missed_ticks"] += 1
        tracks[track_idx]["age"] += 1

    # Unmatched detections: birth new tracks
    for det_idx in unmatched_detections:
        det = detections[det_idx]
        tracks.append(create_track(next_id, det))
        next_id += 1
    
    # Removing dead tracks    
    surviving_tracks = []
    for track in tracks:
        if track["confirmed"]:
            if track["missed_ticks"] < max_missed_confirmed:
                surviving_tracks.append(track)
        else:
            # Drop tentative tracks if they miss too much OR fail M-of-N after N frames
            failed_init = track["age"] >= init_window and track["hits"] < min_hits
            if track["missed_ticks"] < max_missed_tentative and not failed_init:
                surviving_tracks.append(track)

    return surviving_tracks, next_id


