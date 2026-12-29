Radar Plot Track Reconstruction

## 1. Background

You are given a dataset containing radar plots collected over a short time interval. Each plot represents a radar detection at a specific timestamp and geographic position.

The original data was generated from several moving targets. However, the target identity information has been removed. Your task is to reconstruct the most likely tracks from the set of radar plots.

A **track** is a sequence of plots that likely belong to the same physical moving object.

---

## 2. Objective

Given a CSV file containing radar plots, reconstruct the target tracks and estimate motion parameters for each reconstructed track.

For each track, provide:

1. The list of radar plots assigned to the track.
2. Estimated speed.
3. Estimated heading.
4. Optional confidence or quality information.

The solution should be able to run not only on the provided dataset, but also on a hidden evaluation dataset with the same input format.

---

## 3. Input Data

You will receive a JSON file:

```text
plots.json
```

Each row represents one radar plot.

### Types

| Column      |                              Type | Description                         |
| ----------- | --------------------------------: | ----------------------------------- |
| `id`        |                           integer | Unique identifier of the radar plot |
| `timestamp` | ISO 8601 string or Unix timestamp | Time when the plot was generated    |
| `latitude`  |                             float | Latitude in degrees                 |
| `longitude` |                             float | Longitude in degrees                |
| `altitude`  |                             float | Altitude in meters                  |

### Example Input

```json
[
  {
    "id": 1,
    "latitude": -29.338393142992835,
    "longitude": 22.091530940321856,
    "altitude": 180,
    "timestamp": "2026-06-10T05:43:32.305Z"
  },
  {
    "id": 2,
    "latitude": -29.338235726985648,
    "longitude": 22.09039819385982,
    "altitude": 200,
    "timestamp": "2026-06-10T05:43:32.305Z"
  }
]
```

The input data may contain:

- Multiple moving targets
- Measurement noise
- Irregular timestamps
- Missing detections
- False plots / clutter
- Targets with different speeds and headings
- Targets that may pass close to each other

The data may already be sorted by timestamp, but your solution should not rely on this assumption.

---

## 4. Expected Output

Your program should generate an output file:

```text
tracks.json
```

The output should contain a list of reconstructed tracks.

### Required Output Structure

```json
[
  {
    "track_id": "T1",
    "plot_ids": [1, 5, 9, 14, 20],
    "average_speed_mps": 18.4,
    "average_heading_deg": 72.1,
    "points": [
      {
        "plot_id": 1,
        "timestamp": "2026-06-10T10:00:00.000Z",
        "latitude": 25.123456,
        "longitude": 55.123456,
        "altitude": 120.0,
        "speed_mps": null,
        "heading_deg": null
      },
      {
        "plot_id": 5,
        "timestamp": "2026-06-10T10:00:01.000Z",
        "latitude": 25.1236,
        "longitude": 55.1239,
        "altitude": 120.5,
        "speed_mps": 18.1,
        "heading_deg": 71.8
      }
    ]
  }
]
```

### Output Field Description

| Field                 | Description                                                             |
| --------------------- | ----------------------------------------------------------------------- |
| `track_id`            | Unique ID assigned by your algorithm                                    |
| `plot_ids`            | Ordered list of plot IDs belonging to this track                        |
| `average_speed_mps`   | Estimated average speed of the track in meters per second               |
| `average_heading_deg` | Estimated average heading in degrees                                    |
| `points`              | Ordered list of assigned plots with optional per-point motion estimates |
| `speed_mps`           | Estimated speed at this point, if available                             |
| `heading_deg`         | Estimated heading at this point, if available                           |

### Heading Convention

```text
0°   = North
90°  = East
180° = South
270° = West
```

For the first point of a track, speed and heading may be `null`.

---

## 5. Task Requirements

### 5.1 Reconstruct Tracks

Assign radar plots to likely target tracks.

A plot should normally belong to no more than one track.

Your algorithm should be able to handle:

- Several simultaneous targets
- Different target speeds
- Short gaps between detections
- Noisy measurements
- Possible false detections

---

### 5.2 Estimate Speed

For each track, estimate speed in meters per second.

You may provide:

- Average speed per track
- Per-point speed estimates

Speed should be computed using physical distance and time difference, not latitude/longitude degree difference directly.

---

### 5.3 Estimate Heading

For each track, estimate heading in degrees.

Heading should represent the direction of movement over the ground.

The heading should follow the convention:

```text
0° = north, 90° = east, 180° = south, 270° = west
```

---

### 5.4 Handle Geospatial Coordinates Correctly

Latitude and longitude should be converted into a local metric coordinate system before computing distances, speeds, and motion predictions.

Acceptable approaches include:

- Local ENU coordinate system
- UTM projection
- Haversine/geodesic distance for pairwise distance calculations

A solution that treats latitude and longitude degrees as simple Cartesian meters will be considered incorrect.

---

### 5.5 Be Robust to Hidden Test Data

Your code will be evaluated on another dataset with the same input format but different target trajectories.

Avoid hardcoding:

- Number of tracks
- Specific plot IDs
- Specific timestamps
- Specific coordinate ranges
- Specific trajectory shapes

---

## 6. Deliverables

Please submit the following.

### 6.1 Source Code

The code should be possible to run locally.

Example:

```bash
./tracker.sh plots.json tracks.json
```

---

### 6.2 Output File

Submit the generated output file for the provided dataset:

```text
tracks.json
```

---

### 6.3 Short Technical Explanation

Include a `README.md` or short report describing:

1. Your algorithmic approach.
2. Assumptions made.
3. How you handle noisy plots.
4. How you handle missed detections.
5. How you handle false plots / clutter.
6. How speed and heading are calculated.
7. Limitations of your solution.
8. How you would improve the solution with more time.

---

## 7. Evaluation Criteria

Your solution will be evaluated using both the provided dataset and a hidden dataset with the same input format.

### 7.1 Track Reconstruction Quality

We will compare your reconstructed tracks with hidden ground truth.

Important factors:

- Correct plot-to-track assignment
- Number of recovered tracks
- Track fragmentation
- Track identity switches
- Handling of crossing or nearby tracks
- Handling of missing detections
- Rejection of false plots

---

### 7.2 Speed and Heading Accuracy

We will evaluate whether your speed and heading estimates are physically reasonable and close to the expected values.

Metrics may include:

- Mean absolute speed error
- Mean absolute heading error
- Detection of unrealistic jumps

When comparing heading values, remember that heading is circular. For example, `359°` and `1°` differ by `2°`, not `358°`.

---

### 7.3 Algorithm Quality

We will assess whether the solution demonstrates good tracking logic, for example:

- Coordinate conversion from LLA to meters
- Time-aware association
- Motion prediction
- Gating by distance, speed, or acceleration
- Track lifecycle management
- Robustness to noise and missing data

---

### 7.4 Code Quality

We will consider:

- Clear structure
- Readability
- Reproducibility
- Reasonable parameter choices
- No hardcoding to the sample dataset
- Ability to run on a hidden dataset

---


## 8. Important Notes

- The number of real targets is not provided.
- Some plots may not belong to any real target.
- Tracks may have missing detections.
- Timestamps may be irregular.
- The solution should be general and should not depend on visual inspection of the provided dataset.
- The solution should not treat latitude and longitude degrees as metric coordinates.

---

## 9. Optional Extension

If you have extra time, you may also provide:

- Track confidence score
- Plot-level association confidence
- Visualization of reconstructed tracks
- CSV version of the output
- Discussion of how your solution would scale to real-time radar tracking

Example optional confidence field:

```json
{
  "track_id": "T1",
  "confidence": 0.92,
  "plot_ids": [1, 5, 9, 14, 20],
  "average_speed_mps": 18.4,
  "average_heading_deg": 72.1
}
```

---

## 10. Summary

Your goal is to reconstruct object tracks from radar plots where the original target identities have been removed.

A strong solution should demonstrate:

- Correct geospatial distance handling
- Time-aware plot association
- Robust multi-target tracking logic
- Reasonable speed and heading estimation
- Good explanation of assumptions and limitations

The final output should be a machine-readable list of tracks and their assigned radar plots.
