import threading
import time
import can
import json
import csv
import argparse
from pprint import PrettyPrinter
from HoploMessage import *
from datetime import datetime
from queue import Queue

class StoppableThreadCANBus(threading.Thread):
    def __init__(self, *args, **kwargs):
        super(StoppableThreadCANBus, self).__init__(*args, **kwargs)
        self._stop_event = threading.Event()
        self.tracksQueue = Queue()
        self.bCreateCSV = True
    def stop(self):
        self._stop_event.set()

    def stopped(self):
        return self._stop_event.is_set()
    
    def getTracksQueue(self):
        return self.tracksQueue
    
    def setCSVOutputFlag(self, outputFlag):
        self.bCreateCSV = outputFlag
    
    def run(self):
        bus = can.interface.Bus(channel="PCAN_USBBUS1", interface='pcan', bitrate=250000)

        currentTrackMsg = None
        currentZegMsg = None

        base_filename = "hoplo_tracks-output.csv"
        timestamp = datetime.now().strftime("%Y%m%d%H%M")
        outFilename = f"generated\\{base_filename}_{timestamp}.csv"

        bHeadersWritten = False
        writer = None
        pp = PrettyPrinter()

        with open(outFilename, "w", newline="") as f:
            # try:
            while not self.stopped():
                try:
                    msg = bus.recv(timeout=1)
                    if(msg is not None):
                        if(msg.arbitration_id == 0xcff0080):
                            currentZegMsg = ZegMessage(msg)
                            
                            # print(f"ID: Msg1 | Data: {msg.data.hex()}")
                            # pp.pprint(currentZegMsg.to_dict())
                        if(msg.arbitration_id == 0xcff0380):
                            if(currentTrackMsg is None):
                                currentTrackMsg = TrackMessageV2()
                            currentTrackMsg.add_msg(msg)
                            
                            if(currentTrackMsg.check_if_complete()):
                                emptyTracks = 0
                                if(bHeadersWritten == False):
                                    if(currentTrackMsg.header.num_tracks > 0 and self.bCreateCSV == True):
                                        writer = csv.DictWriter(f, currentTrackMsg.payloads[0].to_dict())
                                        writer.writeheader()
                                        bHeadersWritten = True
                                for track in currentTrackMsg.payloads:
                                    if(track.x == 0 and track.y == 40.95):
                                        emptyTracks += 1
                                    else:
                                        # pp.pprint(track.to_dict())
                                        print(track.to_dict())
                                    if(self.bCreateCSV == True):
                                        writer.writerow(track.to_dict())
                                    if(track.track_id == 0):
                                        self.tracksQueue.put(track)
                                # pp.pprint(currentTrackMsg.to_dict())
                                print(f"num Tracks: {currentTrackMsg.header.num_tracks} empty tracks: {emptyTracks}")

                                
                                


                                currentTrackMsg = None

                            # print(f"ID: Msg3 | Data: {msg.data.hex()}")
                except can.CanError:
                    pass
        # except KeyboardInterrupt:
            bus.shutdown()
            print("Exiting")





if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Hoplo Tracks Parser with disable logging flag.")
    parser.add_argument('--disable_csv', action='store_true', help="Disable csv output")
    args = parser.parse_args()


    myThread = StoppableThreadCANBus()
    try:
        if args.disable_csv:
            myThread.setCSVOutputFlag(False)
        myThread.start()
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        myThread.stop()
        myThread.join()
        
    