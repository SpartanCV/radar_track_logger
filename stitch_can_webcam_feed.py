import time
from threading import Thread
from  pcan_tracks_decoder import StoppableThreadCANBus
from webcam_logger import StoppableVideoCaptureThread
import webcam_logger
import argparse

parser = argparse.ArgumentParser(description="Tool to Log Camera & Radar Data for post analysis")
parser.add_argument('--camindex', type=int, default=2, help="Camera Index to use")

args = parser.parse_args()


#Note for realsense camera, use vid_idx = 2
#For Logitech BRIO, use vid_idx = 1
myVideoThread = StoppableVideoCaptureThread(vid_idx = args.camindex)
myCANThread = StoppableThreadCANBus()
try:
    myVideoThread.start()
    myCANThread.start()
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    myVideoThread.stop()
    myCANThread.stop()

    myVideoThread.join()
    myCANThread.join()
        
    
