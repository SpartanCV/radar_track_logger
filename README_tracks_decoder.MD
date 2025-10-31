# Python Logger for Tracks & Camera

## Package Requirements

` pip install -r requirements.txt `

## Hardware Requirements

1. Peak PCAN Analyzer
1. Hoplo System CANBus data rate is 250kbps

# Instructions

1. Connect PCAN Analyzer to PC.

## Standalone Tracks Logger (Informational Only)
1. Launch `python pcan_tracks_decoder.py`
    * If there is data coming from your Hoplo, you should see an output similar to this 
    ```
    num Tracks: 1 empty tracks: 0
    {'angle': 66,
     'rcs': 24,
     'seq_no': 2,
     'timestamp': 1724270044.2232764,
     'track_id': 0,
     'vel': 0.0,
     'x': 2.33,
     'y': 1.01}
 
     ```

    * This will create a CSV file with a name of `hoplo_tracks-output.csv_{timestamp}.csv`
1. To Stop, use `CTRL+C` to end the logging

