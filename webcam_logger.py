import cv2
import csv
import time
import threading
import uptime
from datetime import datetime
import signal
import argparse

class StoppableVideoCaptureThread(threading.Thread):
    def __init__(self, vid_idx = 0, *args, **kwargs):
        super(StoppableVideoCaptureThread, self).__init__(*args, **kwargs)
        self._stop_event = threading.Event()
        # signal.signal(signal.SIGINT, self.signal_handler)

        # Init video capture objects
        self.vid_capture = cv2.VideoCapture(vid_idx, cv2.CAP_DSHOW)
        if not self.vid_capture.isOpened():
            raise Exception("Could not open video device. Try a different one")
        base_filename = "frame_timestamps"
        timestamp = datetime.now().strftime("%Y%m%d%H%M")
        self.csv_fileout = f"generated/{base_filename}_{timestamp}.csv"
        self.vid_fileout = f"generated/{base_filename}_{timestamp}.avi"
        # Define the codec and create a VideoWriter object

        #Note Use XVID for the built in webcam on most laptops
        #vid_cod = cv2.VideoWriter_fourcc(*'XVID')
        #For Logitech Brio, use MJPG
        vid_cod = cv2.VideoWriter_fourcc('M','J','P','G')
        self.vid_capture.set(cv2.CAP_PROP_FOURCC, vid_cod)
        self.vid_capture.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.vid_capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.vid_capture.set(cv2.CAP_PROP_FPS, 30)
        self.vid_output = cv2.VideoWriter(self.vid_fileout, vid_cod, 20.0, (640, 480))
        # Initialize CSV file for frame IDs and timestamps
        self.csv_filehandler = open(self.csv_fileout, "w", newline="")
        self.csv_writer = csv.writer(self.csv_filehandler)
        self.csv_writer.writerow(["Frame ID", "Timestamp"])
        self.timestamp = None

    def stop(self):
        self._stop_event.set()

    def stopped(self):
        return self._stop_event.is_set()
    
    def signal_handler(self, sig, frame):
        print("Signal Catcher!")
        self.stop()

    def set_timestamp(self, timestamp: dict):
        self.timestamp = timestamp
    
    def run(self):
        print("Camera thread started")
        frame_id = 0
        while not self.stopped():
            # Get a frame from the webcam
            ret_val, frame = self.vid_capture.read()

            # Add timestamp to the frame
            timestamp = time.time()            
            cv2.putText(frame,  f"Timestamp: {timestamp:.2f}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            if self.timestamp is not None:
                cv2.putText(frame,  f"CPU Cycle Time: {self.timestamp['time']:.2f}", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                cv2.putText(frame,  f"Frame No.: {self.timestamp['frame_num']}", (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                cv2.putText(frame,  f"SubFrame No.: {self.timestamp['subframe_num']}", (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)



            # Write the frame to the output video
            self.vid_output.write(frame)

            # Save frame ID and timestamp to CSV
            self.csv_writer.writerow([frame_id, timestamp])

            # Display the frame (optional)
            if frame is not None:
                cv2.imshow('Webcam Video Feed', frame)

            # Press 'q' to exit the loop
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

            frame_id += 1

        # Release the video capture, writer, and close CSV file
        self.vid_capture.release()
        self.vid_output.release()
        self.csv_filehandler.close()

        # Close all OpenCV windows
        cv2.destroyAllWindows()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Webcam logger for CSV timestamps")
    parser.add_argument('--camindex', type=int, default=2, help="Camera Index to use")

    args = parser.parse_args()
    myThread = StoppableVideoCaptureThread(vid_idx = args.camindex)
    try:
        myThread.start()
        while myThread.is_alive():
            time.sleep(1)
    except KeyboardInterrupt:
        myThread.stop()
        myThread.join()
    print("Program exiting")
        