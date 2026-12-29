# Segmentation / sampling
HZ = 1                      # Sampling done in original dataset
CADENCE_WINDOW = 0.05       # Range with every sampling
DUPLICATE_WEIGHT = 0.04     # less weightage for duplicate points present

# Gating & association
USE_MAHALANOBIS = True      # If false, euclidean calculation is used.
MAX_SPEED = 400.0           # Target max speed. 
MAHA_THRESHOLD = 10

# Kalman Filter parameters
ACCEL_STD = 1.0      # Process noise (Q)
POS_STD = 5.0        # Measurement noise (R)
INIT_POS_VAR = 10.0  # Initial position variance (P)
INIT_VEL_VAR = 500.0 # Initial velocity variance (P)

# Track lifecycle (M-of-N confirmation & deletion)
MIN_HITS = 3                # Minimum hits needed for a track to be created
INIT_WINDOW = 5             # Minimum hits needed to survive as a initialized track
MAX_MISSED_TENTATIVE = 2    # For coasting when data is not available
MAX_MISSED_CONFIRMED = 5    # Confirmed missing targer

# Others
SHOW_PLOTS= True #show plots in output