# Python Logger for Tracks & Camera

## Package Requirements

` pip install -r requirements.txt `

## Hardware Requirements

1. Peak PCAN Analyzer
1. Logitech BRIO Webcam/Intel Realsense Camera
1. Built in webcam should be enabled (to make Logitech BRIO index number 1)
1. Hoplo System CANBus data rate is 250kbps
1. Sensor ID is 0 (CAN Source address = 0x80)

# Instructions

1. Connect Logitech BRIO to your PC. It's recommended to directly connect this to your laptop if possible due to the bandwidth requirements of this device.
1. Connect PCAN Analyzer to PC.
1. Enable `CANCYCLETIMEMSG3 = 1` on the configuration of the Hoplo Sensor
    1.  If you are limiting the tracks to the configured region of interest also set `TRACKEROUTPUTROI = 1`
    1. If you want empty tracks to be output set `TRACKEROUTPUTROI = 3`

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

## Standalone Webcam Logger (Informational Only)
1. Launch `python webcam_logger.py`
    * If your camera index is different than what is in the script, provide the argument `--camindex` with the index you wish to use
    * If Successful, you should see `Camera thread started` and a window popping up with the webcam camera feed
1. This will create a filename like `frame_timestamps.csv_{timestamp.csv}` and `frame_timestamps.csv_{timestamp}.avi`
    * The CSV file contains timestamps of every frame that was drawn
    * The .avi file is the video that was recorded
1. To stop the recording, click the video window and type the letter `q` in there to quit the process.
## Stitching the Data Together

1. Launch `python stitch_can_webcam_feed.py`
    * If your camera index is different than what is in the script, provide the argument `--camindex` with the index you wish to use
    * This will launch the two previous scripts (webcam and CAN recorder). 
    * You should see both outputs (webcam and tracks)
1. To Stop both scripts from running, just run `CTRL+C` in your terminal, and everything should gracefully exit.


