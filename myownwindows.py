import tkinter
from tkinter import ttk
from tkinter import messagebox
import tkinter
from tkinter import Tk, ttk
from tkinter import ttk
from tkinter import messagebox
import openpyxl, xlrd
import os
from tkinter import simpledialog
import pathlib
from customtkinter import *
import serial
import tkinter
from tkinter import ttk
from PIL import Image, ImageTk
from tkinter import messagebox
import cv2
import serial
from ultralytics import YOLO
import cvzone
import math
import numpy as np
from cvzone.SerialModule import SerialObject

model = YOLO("waste_detection.pt")

classNames = ["Bottles", "Metal-Cans", "Nothing", "Papers", "Plastics", "e-Waste"]

cap = cv2.VideoCapture(0)
cap.set(3,640)
cap.set(4, 480)

z = [479, 441, 368, 332, 209, 277, 250, 223, 209, 199] #height_pixels
x = [224, 186, 169, 155, 136,131, 125, 102, 100, 89]#pixel width
y = [25, 30, 35, 40, 45, 50, 55, 60, 65, 70] #Real Distance

coff = np.polyfit(x, y, 2) # y = Ax**2 + Bx + C
A, B, C = coff

##Define camera parameters
camera_params = {
    'focal_length': 2000,  # in pixels
    'sensor_size': (23.5, 15.6),  # in mm
    'resolution': (640, 480)  # in pixels
}

def get_distance_from_bbox(bbox, camera_params, object_size):
    """
    Calculate the distance to an object from its bounding box.

    Args:
        bbox (np.ndarray): The bounding box of the object in the format [x, y, width, height].
        camera_params (dict): A dictionary containing the camera's intrinsic parameters:
            - 'focal_length': The focal length of the camera in pixels.
            - 'sensor_size': The size of the camera sensor in mm.
            - 'resolution': The resolution of the camera in pixels.
        object_size (float): The actual size of the object in cm.

    Returns:
        float: The distance to the object in cm.
    """
    x, y, width, height = bbox
    focal_length = camera_params['focal_length']
    sensor_size = camera_params['sensor_size']
    resolution = camera_params['resolution']

    object_width_px = width
    object_height_px = height

    # Calculate the object's size in the image plane (in mm)
    object_width_mm = (object_size / sensor_size[0]) * resolution[0]
    object_height_mm = (object_size / sensor_size[1]) * resolution[1]

    # Calculate the distance to the object
    distance_cm = (object_size * focal_length) / max(object_width_mm, object_height_mm)

    return distance_cm


def get_real_size_from_bbox(bbox, camera_params, object_distance):
    """
    Calculate the real-life width and height of an object from its bounding box.

    Args:
        bbox (np.ndarray): The bounding box of the object in the format [x, y, width, height].
        camera_params (dict): A dictionary containing the camera's intrinsic parameters:
            - 'focal_length': The focal length of the camera in pixels.
            - 'sensor_size': The size of the camera sensor in mm.
            - 'resolution': The resolution of the camera in pixels.
        object_distance (float): The distance to the object in cm.

    Returns:
        tuple: The real-life width and height of the object in cm.
    """
    x, y, width, height = bbox
    focal_length = camera_params['focal_length']
    sensor_size = camera_params['sensor_size']
    resolution = camera_params['resolution']

    object_width_px = width
    object_height_px = height

    # Calculate the object's size in the image plane (in mm)
    object_width_mm = (object_width_px / resolution[0]) * sensor_size[0]
    object_height_mm = (object_height_px / resolution[1]) * sensor_size[1]

    # Calculate the real-life width and height of the object (in mm)
    object_width_cm = (object_width_mm / focal_length) * object_distance * 10
    object_height_cm = (object_height_mm / focal_length) * object_distance * 10

    return object_width_cm, object_height_cm


################################## FOWARD KINEMATICS ##################################################
# Formulars
# x = l1*cos(θ1) + l2*cos(θ1 + θ2)
# y = l1*sin(θ1) + l2*sin(θ1 + θ2)


def forward_kinematics(theta1, theta2, l1, l2):
    """
    Compute the forward kinematics of a two-link SCARA robot.

    Args:
        theta1 (float): Joint angle of the first link (in radians).
        theta2 (float): Joint angle of the second link (in radians).
        l1 (float): Length of the first link.
        l2 (float): Length of the second link.

    Returns:
        x (float): X-coordinate of the end-effector.
        y (float): Y-coordinate of the end-effector.
    """
    x = l1 * np.cos(theta1) + l2 * np.cos(theta1 + theta2)
    y = l1 * np.sin(theta1) + l2 * np.sin(theta1 + theta2)
    return x, y



################################# REVERSE KINEMATICS ##############################################
# Formulars
# θ2 = atan2(±√(x^2 + y^2 - l1^2 - l2^2)/(l1 + l2), (x^2 + y^2 - l1^2 - l2^2)/(2*l1*l2))
# θ1 = atan2(y, x) - atan2(l2*sin(θ2), l1 + l2*cos(θ2))

def inverse_kinematics(x, y, l1, l2):
    """
    Compute the inverse kinematics of a two-link SCARA robot.

    Args:
        x (float): X-coordinate of the end-effector.
        y (float): Y-coordinate of the end-effector.
        l1 (float): Length of the first link.
        l2 (float): Length of the second link.

    Returns:
        theta1 (float): Joint angle of the first link (in radians).
        theta2 (float): Joint angle of the second link (in radians).
    """
    r = np.sqrt(x ** 2 + y ** 2)
    theta2 = np.arctan2(np.sqrt(r ** 2 - l1 ** 2 - l2 ** 2), l1 + l2)
    theta1 = np.arctan2(y, x) - np.arctan2(l2 * np.sin(theta2), l1 + l2 * np.cos(theta2))
    return theta1, theta2

l1 = 27 ## length of link1 from base pulley centre to link1-link2 joint centre in cm
l2 = 27 # Length of link2



ser = None
connected = False
# ser = serial.Serial(port=port, baudrate=115200)

class VisualizeDisplay:
    def __init__(self, master):
        self.master = master
        #master.title("Video Detector")


        # Create a canvas to display the video
        self.canvas = tkinter.Canvas(master, width=680, height=380)
        self.canvas.grid(row=0, column=0, padx=20, pady=10)

        # Create a "Start Detection" button
        self.visualization_button = tkinter.Button(master, text="Visualization", command=self.start_detection,
                                                   font="ariel 13", bg="#326273", fg="white", width=15, height =1)
        self.visualization_button.grid(row=2, column=0, sticky="nws", padx=20, pady=10)

        # Create the "Close" button
        self.close_button = tkinter.Button(master, text="Close", command=self.stop_video,
                                           font="ariel 13", bg="#326273", fg="white", width=15, height =1)
        self.close_button.grid(row=2, column=0, pady=10)

        # Create the "Switch" button
        self.switch_button = tkinter.Button(master, text="Switch to Sort", command=self.switchsort,
                                            font="ariel 13", bg="#326273", fg="white", width=15, height=1)
        self.switch_button.grid(row=2, column=0, sticky="nes", padx=20, pady=10)

        # Load the YOLOv8 model
        self.model = YOLO("waste_detection.pt")

        # Flag to track if the detection is running
        self.is_running = False

    def switchsort(self):
        # self.master.destroy()
        aap = SortDisplay(self.master)

    def start_detection(self):
        user_input = simpledialog.askinteger("Input", "Enter Camera Port:", parent=root, initialvalue=0)
        cam_port = user_input
        # Open the webcam
        self.cap = cv2.VideoCapture(cam_port)

        # Start the video loop
        self.is_running = True
        self.video_loop()

    def video_loop(self):
        if self.is_running:
            # Capture a frame from the webcam
            ret, frame = self.cap.read()

            # Perform object detection using YOLOv8
            results = self.model(frame)[0]
            #success,
            img = frame#cap.read()

            results = model(frame)
            for r in results:
                boxes = r.boxes
                for box in boxes:

                    # Bounding Box
                    x1, y1, x2, y2 = box.xyxy[0]
                    x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 200, 0), 3)
                    # print(x1, y1, x2, y2)
                    w, h = x2 - x1, y2 - y1
                    bbox = int(x1), int(y1), int(w), int(h)
                    cvzone.cornerRect(frame, bbox)
                    # confidence
                    conf = math.ceil((box.conf[0] * 100)) / 100
                    print(conf)
                    # Class name
                    cls = int(box.cls[0])
                    currentClass = classNames[cls]

                    if currentClass == "Nothing":
                        pass
                    elif currentClass == "Bottles" and conf > 0.4:

                        cv2.line(img, (x1, y1), (x2, y1), (0, 0, 255), 5)
                        cv2.line(img, (x1, y1), (x1, y2), (0, 0, 255), 5)
                        w_pixels = x2 - x1
                        h_pixels = y2 - y1

                        # print(w_pixels, h_pixels)
                        distance = w_pixels
                        distanceCM = (A * (distance ** 2)) + (B * distance) + C
                        distanceCM = round(distanceCM, 2)



                        cvzone.putTextRect(img, f'{classNames[cls]} {conf} {distanceCM}',
                                           (max(0, x1), max(30, y1)), scale=2,
                                           thickness=1, offset=3)



                    elif currentClass == "Metal-Cans" and conf > 0.4:

                        cv2.line(img, (x1, y1), (x2, y1), (0, 0, 255), 5)
                        cv2.line(img, (x1, y1), (x1, y2), (0, 0, 255), 5)
                        w_pixels = x2 - x1
                        h_pixels = y2 - y1

                        # print(w_pixels, h_pixels)
                        distance = w_pixels
                        distanceCM = (A * (distance ** 2)) + (B * distance) + C
                        distanceCM = round(distanceCM, 2)

                        cvzone.putTextRect(img, f'{classNames[cls]} {conf} {distanceCM}',
                                           (max(0, x1), max(30, y1)), scale=2,
                                           thickness=1, offset=3)


                    elif currentClass == "Papers" and conf > 0.4:

                        cv2.line(img, (x1, y1), (x2, y1), (0, 0, 255), 5)
                        cv2.line(img, (x1, y1), (x1, y2), (0, 0, 255), 5)
                        w_pixels = x2 - x1
                        h_pixels = y2 - y1

                        # print(w_pixels, h_pixels)
                        distance = w_pixels
                        distanceCM = (A * (distance ** 2)) + (B * distance) + C
                        distanceCM = round(distanceCM, 2)



                        cvzone.putTextRect(img, f'{classNames[cls]} {conf} {distanceCM}',
                                           (max(0, x1), max(30, y1)), scale=2,
                                           thickness=1, offset=3)


                    elif currentClass == "Plastics" and conf > 0.4:

                        cv2.line(img, (x1, y1), (x2, y1), (0, 0, 255), 5)
                        cv2.line(img, (x1, y1), (x1, y2), (0, 0, 255), 5)
                        w_pixels = x2 - x1
                        h_pixels = y2 - y1

                        # print(w_pixels, h_pixels)
                        distance = w_pixels
                        distanceCM = (A * (distance ** 2)) + (B * distance) + C
                        distanceCM = round(distanceCM, 2)

                        cvzone.putTextRect(img, f'{classNames[cls]} {conf} {distanceCM}',
                                           (max(0, x1), max(30, y1)), scale=2,
                                           thickness=1, offset=3)


                    elif currentClass == "e-Waste" and conf > 0.4:

                        cv2.line(img, (x1, y1), (x2, y1), (0, 0, 255), 5)
                        cv2.line(img, (x1, y1), (x1, y2), (0, 0, 255), 5)
                        w_pixels = x2 - x1
                        h_pixels = y2 - y1

                        # print(w_pixels, h_pixels)
                        distance = w_pixels
                        distanceCM = (A * (distance ** 2)) + (B * distance) + C
                        distanceCM = round(distanceCM, 2)



                        cvzone.putTextRect(img, f'{classNames[cls]} {conf} {distanceCM}',
                                           (max(0, x1), max(30, y1)), scale=2,
                                           thickness=1, offset=3)


            # # Draw the bounding boxes and labels on the frame
            # for result in results.boxes.data:
            #     x1, y1, x2, y2 = result[:4].int()
            #     label = self.model.names[int(result[5])]
            #     confidence = result[4]
            #     cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 0), 2)
            #     cv2.putText(frame, f"{label} ({confidence:.2f})", (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (36, 255, 12), 2)

            # Convert the frame to a Tkinter-compatible image
            img = Image.fromarray(frame)
            img = ImageTk.PhotoImage(image=img)

            # Display the image on the canvas
            self.canvas.create_image(0, 0, anchor=tkinter.NW, image=img)
            self.canvas.image = img

            # Schedule the next frame
            self.master.after(33, self.video_loop)
        else:
            # Release the webcam when the detection is stopped
            self.cap.release()

    def stop_video(self):
        # Stop the video stream
        self.is_running = False
        self.cap.release()
        #self.video_label.destroy()


class SortDisplay:
    def __init__(self, master):
        self.master = master
        #master.title("Video Detector")
        # Create a canvas to display the video
        self.canvas = tkinter.Canvas(master, width=680, height=380)
        self.canvas.grid(row=0, column=0, padx=20, pady=10)

        # Create a "Start Detection" button
        self.visualization_button = tkinter.Button(master, text="Sort", command=self.start_sorting,
                                                   font="ariel 13", bg="#326273", fg="white", width=15, height=1)
        self.visualization_button.grid(row=1, column=0, sticky="nws", padx=20, pady=10)

        # Create the "Close" button
        self.close_button = tkinter.Button(master, text="Close", command=self.stop_sorting,
                                           font="ariel 13", bg="#326273", fg="white", width=15, height=1)
        self.close_button.grid(row=1, column=0, pady=10)

        # Create the "Switch" button
        self.switch_button = tkinter.Button(master, text="Switch to Visualize", command=self.switch,
                                           font="ariel 13", bg="#326273", fg="white", width=15, height=1)
        self.switch_button.grid(row=1, column=0,sticky="nes", padx =20, pady=10)

        # Load the YOLOv8 model
        self.model = YOLO("waste_detection.pt")

        # Flag to track if the detection is running
        self.is_running = False
        self.sort_status = False
        self.stop_status = False
        self.visualization_status = False
    def switch(self):
        # self.master.destroy()
        app = VisualizeDisplay(self.master)

    def start_sorting(self):
        # Open the webcam
        self.cap = cv2.VideoCapture(1)

        # Start the video loop
        self.is_running = True
        self.sort_status = True
        self.video_loop()

    def video_loop(self):
        if self.is_running:
            # Capture a frame from the webcam
            ret, frame = self.cap.read()

            # Perform object detection using YOLOv8
            results = self.model(frame)[0]
            global ser, connected

            if connected and ser is not None:  # Check the occupied status
                # Read a single byte from serial
                # ser = serial.Serial(port=, baudrate=115200)
                data = ser.read().decode()
                is_occupied = data

                if is_occupied == "1":  # if occupied wait
                    pass
                    # Convert the received char back to a boolean
                    # print("Occupied:", is_occupied)
                elif is_occupied == "0":
                    # if not occupied start sorting
                    BottlesCounter = 0
                    MetalCansCounter = 0
                    PapersCounter = 0
                    PlasticsCounter = 0
                    NothingCounter = 0
                    e_WasteCounter = 0
                    while True:
                        success, img = cap.read()
                        results = model(img, stream=True)
                        for r in results:
                            boxes = r.boxes
                            for box in boxes:

                                # Bounding Box
                                x1, y1, x2, y2 = box.xyxy[0]
                                x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
                                cv2.rectangle(img, (x1, y1), (x2, y2), (0, 200, 0), 3)
                                # print(x1, y1, x2, y2)
                                w, h = int(x2 - x1), int(y2 - y1)
                                bbox = int(x1), int(y1), int(w), int(h)
                                # cvzone.cornerRect(img, bbox)
                                # confidence
                                conf = math.ceil((box.conf[0] * 100)) / 100
                                print(conf)
                                # Class name
                                cls = int(box.cls[0])
                                currentClass = classNames[cls]

                                if currentClass == "Nothing":
                                    pass
                                elif currentClass == "Bottles" and conf > 0.25:

                                    cv2.line(img, (x1, y1), (x2, y1), (0, 0, 255), 5)
                                    cv2.line(img, (x1, y1), (x1, y2), (0, 0, 255), 5)
                                    w_pixels = x2 - x1
                                    h_pixels = y2 - y1

                                    # print(w_pixels, h_pixels)
                                    distance = w_pixels
                                    distanceCM = (A * (distance ** 2)) + (B * distance) + C
                                    distanceCM = round(distanceCM, 2)
                                    box = np.array(bbox)
                                    object_width_cm, object_height_cm = get_real_size_from_bbox(box, camera_params,
                                                                                                distanceCM)
                                    object_width_cm = round(object_width_cm, 2)
                                    object_height_cm = round(object_height_cm, 2)
                                    objectCoordinatesCM = (object_width_cm, object_height_cm, distanceCM,)
                                    # (object_width_cm, distanceCM, object_height_cm)
                                    focal_length = camera_params["focal_length"]
                                    x_coordinate = (distanceCM * x1) / focal_length  ##W=(w+d)/f
                                    theta1, theta2 = inverse_kinematics(x_coordinate, distanceCM, l1, l2)
                                    angles = [theta1, theta2]
                                    bin_x = 90
                                    bin_y = 180
                                    bin_height = 200
                                    if self.sort_status == True:
                                        sort_status = 1
                                    else:
                                        sort_status = 0


                                    if self.stop_status == True:
                                        stop_status = 1
                                    else:
                                        stop_status = 0


                                    if self.visualization_status == True:
                                        visualization_status = 1
                                    else:
                                        visualization_status = 0


                                    theta3, theta4 = inverse_kinematics(bin_x, bin_y, l1, l2)
                                    results = (theta1, theta2, object_height_cm,
                                               object_width_cm, currentClass, conf,
                                               theta3, theta4, bin_height, sort_status, stop_status, visualization_status)
                                    BottlesCounter +=1


                                    cvzone.putTextRect(img, f'{classNames[cls]} {conf} {distanceCM}',
                                                       (max(0, x1), max(30, y1)), scale=2,
                                                       thickness=1, offset=3)
                                    ser.write(results)

                                elif currentClass == "Metal-Cans" and conf > 0.25:
                                    cv2.line(img, (x1, y1), (x2, y1), (0, 0, 255), 5)
                                    cv2.line(img, (x1, y1), (x1, y2), (0, 0, 255), 5)
                                    w_pixels = x2 - x1
                                    h_pixels = y2 - y1

                                    # print(w_pixels, h_pixels)
                                    distance = w_pixels
                                    distanceCM = (A * (distance ** 2)) + (B * distance) + C
                                    distanceCM = round(distanceCM, 2)
                                    box = np.array(bbox)
                                    object_width_cm, object_height_cm = get_real_size_from_bbox(box, camera_params,
                                                                                                distanceCM)
                                    object_width_cm = round(object_width_cm, 2)
                                    object_height_cm = round(object_height_cm, 2)
                                    objectCoordinatesCM = (object_width_cm, object_height_cm, distanceCM,)
                                    # (object_width_cm, distanceCM, object_height_cm)
                                    focal_length = camera_params["focal_length"]
                                    x_coordinate = (distanceCM * x1) / focal_length  ##W=(w+d)/f
                                    theta1, theta2 = inverse_kinematics(x_coordinate, distanceCM, l1, l2)
                                    angles = [theta1, theta2]
                                    bin_x = 90
                                    bin_y = 180
                                    bin_height = 200
                                    theta3, theta4 = inverse_kinematics(bin_x, bin_y, l1, l2)
                                    results = (theta1, theta2, object_height_cm,
                                               object_width_cm, currentClass, conf,
                                               theta3, theta4, bin_height, self.sort_status, self.stop_status,
                                               self.visualization_status)
                                    MetalCansCounter += 1

                                    cvzone.putTextRect(img, f'{classNames[cls]} {conf} {distanceCM}',
                                                       (max(0, x1), max(30, y1)), scale=2,
                                                       thickness=1, offset=3)
                                    ser.write(results)

                                elif currentClass == "Papers" and conf > 0.25:
                                    cv2.line(img, (x1, y1), (x2, y1), (0, 0, 255), 5)
                                    cv2.line(img, (x1, y1), (x1, y2), (0, 0, 255), 5)
                                    w_pixels = x2 - x1
                                    h_pixels = y2 - y1

                                    # print(w_pixels, h_pixels)
                                    distance = w_pixels
                                    distanceCM = (A * (distance ** 2)) + (B * distance) + C
                                    distanceCM = round(distanceCM, 2)
                                    box = np.array(bbox)
                                    object_width_cm, object_height_cm = get_real_size_from_bbox(box, camera_params,
                                                                                                distanceCM)
                                    object_width_cm = round(object_width_cm, 2)
                                    object_height_cm = round(object_height_cm, 2)
                                    objectCoordinatesCM = (object_width_cm, object_height_cm, distanceCM,)
                                    # (object_width_cm, distanceCM, object_height_cm)
                                    focal_length = camera_params["focal_length"]
                                    x_coordinate = (distanceCM * x1) / focal_length  ##W=(w+d)/f
                                    theta1, theta2 = inverse_kinematics(x_coordinate, distanceCM, l1, l2)
                                    angles = [theta1, theta2]
                                    bin_x = 90
                                    bin_y = 180
                                    bin_height = 200
                                    theta3, theta4 = inverse_kinematics(bin_x, bin_y, l1, l2)
                                    results = (theta1, theta2, object_height_cm,
                                               object_width_cm, currentClass, conf,
                                               theta3, theta4, bin_height, self.sort_status, self.stop_status,
                                               self.visualization_status)
                                    PapersCounter += 1

                                    cvzone.putTextRect(img, f'{classNames[cls]} {conf} {distanceCM}',
                                                       (max(0, x1), max(30, y1)), scale=2,
                                                       thickness=1, offset=3)
                                    ser.write(results)

                                elif currentClass == "Plastics" and conf > 0.25:

                                    cv2.line(img, (x1, y1), (x2, y1), (0, 0, 255), 5)
                                    cv2.line(img, (x1, y1), (x1, y2), (0, 0, 255), 5)
                                    w_pixels = x2 - x1
                                    h_pixels = y2 - y1

                                    # print(w_pixels, h_pixels)
                                    distance = w_pixels
                                    distanceCM = (A * (distance ** 2)) + (B * distance) + C
                                    distanceCM = round(distanceCM, 2)
                                    box = np.array(bbox)
                                    object_width_cm, object_height_cm = get_real_size_from_bbox(box, camera_params,
                                                                                                distanceCM)
                                    object_width_cm = round(object_width_cm, 2)
                                    object_height_cm = round(object_height_cm, 2)
                                    objectCoordinatesCM = (object_width_cm, object_height_cm, distanceCM,)
                                    # (object_width_cm, distanceCM, object_height_cm)
                                    focal_length = camera_params["focal_length"]
                                    x_coordinate = (distanceCM * x1) / focal_length  ##W=(w+d)/f
                                    theta1, theta2 = inverse_kinematics(x_coordinate, distanceCM, l1, l2)
                                    angles = [theta1, theta2]
                                    bin_x = 90
                                    bin_y = 180
                                    bin_height = 200
                                    theta3, theta4 = inverse_kinematics(bin_x, bin_y, l1, l2)
                                    results = (theta1, theta2, object_height_cm,
                                               object_width_cm, currentClass, conf,
                                               theta3, theta4, bin_height, self.sort_status, self.stop_status,
                                               self.visualization_status)
                                    PlasticsCounter += 1

                                    cvzone.putTextRect(img, f'{classNames[cls]} {conf} {distanceCM}',
                                                       (max(0, x1), max(30, y1)), scale=2,
                                                       thickness=1, offset=3)
                                    ser.write(results)

                                elif currentClass == "e-Waste" and conf > 0.25:
                                    cv2.line(img, (x1, y1), (x2, y1), (0, 0, 255), 5)
                                    cv2.line(img, (x1, y1), (x1, y2), (0, 0, 255), 5)
                                    w_pixels = x2 - x1
                                    h_pixels = y2 - y1

                                    # print(w_pixels, h_pixels)
                                    distance = w_pixels
                                    distanceCM = (A * (distance ** 2)) + (B * distance) + C
                                    distanceCM = round(distanceCM, 2)
                                    box = np.array(bbox)
                                    object_width_cm, object_height_cm = get_real_size_from_bbox(box, camera_params,
                                                                                                distanceCM)
                                    object_width_cm = round(object_width_cm, 2)
                                    object_height_cm = round(object_height_cm, 2)
                                    objectCoordinatesCM = (object_width_cm, object_height_cm, distanceCM,)
                                    # (object_width_cm, distanceCM, object_height_cm)
                                    focal_length = camera_params["focal_length"]
                                    x_coordinate = (distanceCM * x1) / focal_length  ##W=(w+d)/f
                                    theta1, theta2 = inverse_kinematics(x_coordinate, distanceCM, l1, l2)
                                    angles = [theta1, theta2]
                                    bin_x = 90
                                    bin_y = 180
                                    bin_height = 200
                                    theta3, theta4 = inverse_kinematics(bin_x, bin_y, l1, l2)
                                    results = (theta1, theta2, object_height_cm,
                                               object_width_cm, currentClass, conf,
                                               theta3, theta4, bin_height, self.sort_status, self.stop_status,
                                               self.visualization_status)
                                    e_WasteCounter += 1

                                    cvzone.putTextRect(img, f'{classNames[cls]} {conf} {distanceCM}',
                                                       (max(0, x1), max(30, y1)), scale=2,
                                                       thickness=1, offset=3)
                                    ser.write(results)

                    path = "C:/Users/ASUS/Desktop/Yolo/perfomance.xlsx"
                    workbook = openpyxl.load_workbook(path)
                    sheet = workbook.active
                    if not os.path.exists(filepath):
                        workbook = openpyxl.Workbook()
                        sheet = workbook.active
                        heading = ["Bottles", "Metal Cans", "Papers", "Plastics", "e-Waste"]
                        sheet.append(heading)
                        workbook.save(filepath)
                    workbook = openpyxl.load_workbook(filepath)
                    sheet = workbook.active
                    sheet.append([BootlesCounter, MetalsCounter, PapersCounter, PlasticCounter, e-Waste])
                    workbook.save(filepath)

                    # Convert the frame to a Tkinter-compatible image
                    img = Image.fromarray(frame)
                    img = ImageTk.PhotoImage(image=img)

                    # Display the image on the canvas
                    self.canvas.create_image(0, 0, anchor=tkinter.NW, image=img)
                    self.canvas.image = img

                    # Schedule the next frame
                    self.master.after(33, self.video_loop)


            else:
                messagebox.showinfo(title='Connection Error', message='No connection found,'
                            ' Please make sure the arm is connected to the right port number')
                self.cap.release()


        else:
            # Release the webcam when the detection is stopped
            self.cap.release()

    def stop_sorting(self):
        # Stop the video stream
        self.is_running = False
        self.cap.release()
        #self.video_label.destroy()


def center_window(width, height):
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f'{width}x{height}+{x}+{y}')

class WelcomeWindow(tkinter.Frame):
    def __init__(self, master):
        super().__init__()
        self.master = master
        self.master.title("Welcome")
        center_window(380, 250)
        self.master.resizable(False, False)
        self.master.configure(bg="#326273")

        self.frame = tkinter.Frame(self)
        self.frame.pack()
        self.frame.configure(bg="#326273")

        ###login infor
        self.login_frame = tkinter.LabelFrame(self.frame, text="Login Information", font="arial13", bg="#326273", fg="#fff")
        self.login_frame.grid(row=0, column=0, padx=20, pady=10)

        username_label = tkinter.Label(self.login_frame, text="Username", font="arial13", bg="#326273", fg="#fff")
        username_label.grid(row=0, column=0)
        self.username_entry = tkinter.Entry(self.login_frame, width=15, bd=1.5, font=20)
        self.username_entry.grid(row=0, column=1)

        password_label = tkinter.Label(self.login_frame, text="Password", font="arial13", bg="#326273", fg="#fff")
        password_label.grid(row=1, column=0)
        self.password_entry = tkinter.Entry(self.login_frame, show="*", width=15, bd=1.5, font=20)
        self.password_entry.grid(row=1, column=1)

        for widget in self.login_frame.winfo_children():
            widget.grid_configure(padx=10, pady=5)

        # Control buttons

        login_button = tkinter.Button(self.frame, text="Login", command=self.login, font="ariel 13",
                                      bg="#326273", fg="white", width=15, height=1)
        login_button.grid(row=1, column=0, sticky="nws", padx=20, pady=10)

        sign_up_button = tkinter.Button(self.frame, text="Sign Up", command=self.signup, font="ariel 13",
                                        bg="#326273", fg="white", width=15, height=1)
        sign_up_button.grid(row=1, column=0, sticky="nes", padx=20, pady=10)

        exit1_button = tkinter.Button(self.frame, text="Exit", command=self.close, font="ariel 13",
                                      bg="#326273", fg="white", width=15, height=1)
        exit1_button.grid(row=2, column=0, sticky="news", padx=20, pady=10)


        # login_button = tkinter.Button(self, text="Login", width=10, command=self.on_login)
        # login_button.pack(padx=20, pady=(20, 10))
        #
        # register_button = tkinter.Button(self, text="Register", width=10, command=self.on_register)
        # register_button.pack(pady=10)


        self.pack()

    def login(self):
        username = self.username_entry.get()
        password = self.password_entry.get()

        path = "C:/Users/ASUS/Desktop/Yolo/data.xlsx"
        workbook = openpyxl.load_workbook(path)
        sheet = workbook.active

        list_values = list(sheet.values)
        for value_tuple in list_values[1:]:
            # print(value_tuple)
            if value_tuple[6] == username and value_tuple[7] == password:
                # print(username + " " + password)
                messagebox.showinfo("Login Successful", "Login Successful")
                for widget in self.winfo_children():
                    widget.destroy()
                self.destroy()
                MainWindow(self.master)
            else:
                messagebox.showerror("Error", "Incorrect login details")


    def signup(self):
        for widget in self.winfo_children():
            widget.destroy()
        self.destroy()
        SignUpWindow(self.master)

    def close(self):
        for widget in self.winfo_children():
            widget.destroy()
        self.destroy()
        root.destroy()
        #WelcomeWindow(self.master)

class SignUpWindow(tkinter.Frame):
    def __init__(self, master):
        super().__init__()
        self.master = master
        self.master.title("Sign Up")
        self.master.resizable(False, False)
        center_window(660, 560)
        self.configure(bg="#326273")
        self.pack()

        self.frame = tkinter.Frame(self)
        self.frame.pack()
        self.frame.configure(bg="#326273")

        ####Saving User Information
        self.user_info_frame = tkinter.LabelFrame(self.frame, text="User Information", font="arial13", bg="#326273", fg="#fff")
        self.user_info_frame.grid(row=0, column=0, padx=20, pady=10)

        first_name_label = tkinter.Label(self.user_info_frame, text="First Name", font="arial13", bg="#326273", fg="#fff")
        first_name_label.grid(row=0, column=0)
        last_name_label = tkinter.Label(self.user_info_frame, text="Last Name", font="arial13", bg="#326273", fg="#fff")
        last_name_label.grid(row=0, column=1)

        self.first_name_entry = tkinter.Entry(self.user_info_frame, width=15, bd=1.5, font=20)
        self.first_name_entry.grid(row=1, column=0)
        self.last_name_entry = tkinter.Entry(self.user_info_frame, width=15, bd=1.5, font=20)
        self.last_name_entry.grid(row=1, column=1)

        title_label = tkinter.Label(self.user_info_frame, text="Title", font="arial13", bg="#326273", fg="#fff")
        title_label.grid(row=0, column=2)
        self.title_combobox = ttk.Combobox(self.user_info_frame, values=("Mr", "Mrs", "Ms", "Dr", "Eng", ""),
                                      state="r", width=15, font=20)
        self.title_combobox.grid(row=1, column=2)
        self.title_combobox.set("Mr")

        age_label = tkinter.Label(self.user_info_frame, text="Age", font="arial13", bg="#326273", fg="#fff")
        age_label.grid(row=2, column=0)
        self.age_spinbox = ttk.Spinbox(self.user_info_frame, from_=18, to=100, increment=1, width=15, font=20)
        self.age_spinbox.grid(row=3, column=0)

        regnumber_label = tkinter.Label(self.user_info_frame, text="Registration Number", font="arial13", bg="#326273",
                                        fg="#fff")
        regnumber_label.grid(row=2, column=1)
        self.regnumber_entry = tkinter.Entry(self.user_info_frame, width=15, bd=1.5, font=20)
        self.regnumber_entry.grid(row=3, column=1)

        position_label = tkinter.Label(self.user_info_frame, text="Position", font="arial13", bg="#326273", fg="#fff")
        position_label.grid(row=2, column=2)
        self.position_combobox = ttk.Combobox(self.user_info_frame, values=("Operator", "Supervisor", "Manager", "Maintenance"),
                                         state="r", width=15, font=20)
        self.position_combobox.grid(row=3, column=2)
        self.position_combobox.set("Operator")

        for widget in self.user_info_frame.winfo_children():
            widget.grid_configure(padx=10, pady=5)

        # Login Information
        self.login_frame = tkinter.LabelFrame(self.frame, text="Login Information", font="arial13", bg="#326273", fg="#fff")
        self.login_frame.grid(row=1, column=0, sticky="news", padx=20, pady=10)

        username_label = tkinter.Label(self.login_frame, text="Username", font="arial13", bg="#326273", fg="#fff")
        username_label.grid(row=1, column=0)
        self.username_entry = tkinter.Entry(self.login_frame, width=15, bd=1.5, font=20)
        self.username_entry.grid(row=2, column=0)

        password_label = tkinter.Label(self.login_frame, text="Password", font="arial13", bg="#326273", fg="#fff")
        password_label.grid(row=1, column=1)
        self.password_entry = tkinter.Entry(self.login_frame, show="*", width=15, bd=1.5, font=20)
        self.password_entry.grid(row=2, column=1)

        conf_password_label = tkinter.Label(self.login_frame, text="Confirm Password", font="arial13", bg="#326273",
                                            fg="#fff")
        conf_password_label.grid(row=1, column=2)
        self.conf_password_entry = tkinter.Entry(self.login_frame, show="*", width=15, bd=1.5, font=20)
        self.conf_password_entry.grid(row=2, column=2)

        for widget in self.login_frame.winfo_children():
            widget.grid_configure(padx=10, pady=5)

        # Accept terms
        self.terms_frame = tkinter.LabelFrame(self.frame, text="Terms & Conditions", font="arial13", bg="#326273", fg="#fff")
        self.terms_frame.grid(row=2, column=0, sticky="news", padx=20, pady=10)

        self.accept_var = tkinter.StringVar(value="Not Accepted")
        self.terms_check = tkinter.Checkbutton(self.terms_frame, text="I accept the terms and conditions.",
                                          variable=self.accept_var, onvalue="Accepted", offvalue="Not Accepted",
                                          font="arial13", bg="#326273")
        self.terms_check.grid(row=0, column=0)

        # Button
        button1 = tkinter.Button(self.frame, text="Save Data", command=self.save_data, font="ariel 13",
                                 bg="#326273", fg="white", height=2)
        button1.grid(row=3, column=0, sticky="news", padx=20, pady=10)

        # Control buttons

        button2 = tkinter.Button(self.frame, text="Back", command=self.back, font="ariel 13",
                                 bg="#326273", fg="white", width=30, height=2)
        button2.grid(row=4, column=0, sticky="nes", padx=20, pady=10)

        button3 = tkinter.Button(self.frame, text="Exit", command=self.close_sign_up, font="ariel 13",
                                 bg="#326273", fg="white", width=30, height=2)
        button3.grid(row=4, column=0, sticky="nws", padx=20, pady=10)


        self.pack()

    def back(self):
        for widget in self.winfo_children():
            widget.destroy()
        self.destroy()
        WelcomeWindow(self.master)

    def save_data(self):
        accepted = self.accept_var.get()

        if accepted == "Accepted":
            # User info
            firstname = self.first_name_entry.get()
            lastname = self.last_name_entry.get()
            title = self.title_combobox.get()
            age = self.age_spinbox.get()
            reg = self.regnumber_entry.get()
            position = self.position_combobox.get()

            if firstname and lastname and title and age and reg and position:

                # Login Infor
                username = self.username_entry.get()
                password = self.password_entry.get()
                confirmed = self.conf_password_entry.get()

                if password == confirmed:
                    messagebox.showinfo("Confirmed Password")

                    filepath = "C:/Users/ASUS/Desktop/Yolo/data.xlsx"
                    tkinter.messagebox.showinfo(title="Sign Up", message="Press save data again to save account"
                                                                         " your data")
                    if not os.path.exists(filepath):
                        workbook = openpyxl.Workbook()
                        sheet = workbook.active
                        heading = ["First Name", "Last Name", "Title", "Age", "Registration Number", "Position",
                                   "Username", "Password"]
                        sheet.append(heading)
                        workbook.save(filepath)
                    workbook = openpyxl.load_workbook(filepath)
                    sheet = workbook.active
                    sheet.append([firstname, lastname, title, age, reg, position, username, password])
                    workbook.save(filepath)
                    tkinter.messagebox.showinfo(title="Account Created", message="Your account was successfully "
                                                                 "created! /n You can now login to your account.")

                else:
                    tkinter.messagebox.showwarning("Password does not match")

            else:
                tkinter.messagebox.showwarning(title="Error", message="All user information fields are required.")
        else:
            tkinter.messagebox.showwarning(title="Error", message="You have not accepted the terms")


    def close_sign_up(self):
        for widget in self.winfo_children():
            widget.destroy()
        self.destroy()
        root.destroy()
        # WelcomeWindow(self.master)

class MainWindow(tkinter.Frame):
    def __init__(self, master):
        super().__init__()
        self.master = master
        self.master.title("Automated Waste Sorting")
        self.master.configure(bg="#326273")
        center_window(800, 800)
        #self.master.resizable(False, False)
        self.pack()

        self.frame = tkinter.Frame(self)
        self.frame.configure(bg="#326273")
        self.frame.pack()

        ####Display Screen
        self.display_frame = tkinter.LabelFrame(self.frame, text="Display Screen", font="arial13", bg="#326273", fg="#fff")
        self.display_frame.grid(row=0, column=0, padx=20, pady=10)

        # Operations form

        self.operation_frame = tkinter.LabelFrame(self.frame, text="Controls", font="arial13", bg="#326273", fg="#fff")
        self.operation_frame.grid(row=1, column=0, padx=20, pady=10)

        port_number_label = tkinter.Label(self.operation_frame, text="Port Number", font="arial13", bg="#326273", fg="#fff")
        port_number_label.grid(row=0, column=0)
        self.port_number_entry = tkinter.Entry(self.operation_frame, width=15, bd=1.5, font=20)
        self.port_number_entry.grid(row=0, column=1)

        self.connect_button = tkinter.Button(self.operation_frame, text="Connect", bd=5, command=self.connect, font="ariel 13",
                                        bg="#326273", fg="white", width=15, height=1)
        self.connect_button.grid(row=1, column=0)

        self.disconnect_button = tkinter.Button(self.operation_frame, bd=5, text="Disconnect", command=self.disconnect,
                                           state="disabled",
                                           font="ariel 13", bg="#326273", fg="white", width=15, height=1)
        self.disconnect_button.grid(row=1, column=1)

        self.performance_button = tkinter.Button(self.operation_frame, bd=5, text="Performance", command=self.performance,
                                            state="disabled",
                                            font="ariel 13", bg="#326273", fg="white", width=15, height=1)
        self.performance_button.grid(row=1, column=2)

        # sort_button = tkinter.Button(operation_frame, bd=5, text="Sort", command=sort, state="disabled")
        # sort_button.grid(row=2, column=0)

        # visualize_button = tkinter.Button(operation_frame, bd=5, text="Visualize", command=visualize, state="normal")
        # visualize_button.grid(row=2, column=1)

        # stop_button = tkinter.Button(operation_frame, bd=5, text="Stop", command=stop, state="disabled")
        # stop_button.grid(row=2, column=2)

        self.reset_button = tkinter.Button(self.operation_frame, bd=5, text="Reset", command=self.reset, font="ariel 13",
                                      bg="#326273", fg="white", width=15, height=1)
        self.reset_button.grid(row=3, column=0)

        self.help_button = tkinter.Button(self.operation_frame, bd=5, text="Help?", command=self.help, font="ariel 13",
                                     bg="#326273", fg="white", width=15, height=1)
        self.help_button.grid(row=3, column=1)

        self.history_button = tkinter.Button(self.operation_frame, bd=5, text="History", command=self.history, font="ariel 13",
                                        bg="#326273", fg="white", width=15, height=1)
        self.history_button.grid(row=3, column=2)

        for widget in self.operation_frame.winfo_children():
            widget.grid_configure(padx=10, pady=5)

        self.error_frame = tkinter.LabelFrame(self.frame, text="Information", font="arial13", bg="#326273", fg="#fff")
        self.error_frame.grid(row=2, column=0, padx=20, pady=10)

        self.exit_button = tkinter.Button(self.frame, text="Exit", command=self.close_maindisplay, font="ariel 13",
                                     bg="#326273", fg="white", width=15, height=1)
        self.exit_button.grid(row=3, column=0, sticky="nws", padx=20, pady=10)

        self.back2_button = tkinter.Button(self.frame, text="Back", command=self.backlog, font="ariel 13",
                                      bg="#326273", fg="white", width=15, height=1)
        self.back2_button.grid(row=3, column=0, sticky="nes", padx=20, pady=10)

        app = VisualizeDisplay(self.display_frame)
        # aap = SortDisplay(self.display_frame)

        history_status = False
        help_status = False
        perfomance_status = False


    def connect(self):
        port = self.port_number_entry.get()

        if port:
            global ser, connected  # Access global variables

            try:
                # Open serial port with appropriate settings (adjust baud rate if needed)
                ser = serial.Serial(port=port, baudrate=115200)
                connected = True

                # Update button states
                self.connect_button.config(state="disabled")
                self.disconnect_button.config(state="normal")
                self.performance_button.config(state="normal")
                # sort_button.config(state="normal")
                # visualize_button.config(state="normal")

                # Display connection status
                # data_text.insert(tk.END, "Connected to ESP32 on port: " + port + "\n")
                messagebox.showinfo("Connected Successfull", message="Connected successfully to "+ port)
            except serial.SerialException as e:
                # Handle connection errors
                messagebox.showerror("Connection Error", message="Error connecting to " + port
                                                                 + ". Please make sure you enter the right port number.")
                # data_text.insert(tkinter.END, "Error connecting: " + str(e) + "\n")
                self.connect_button.config(state="normal")
        else:
            messagebox.showerror("Error", "Please enter the port number connected the controller "
                                          "to your computer")
            self.connect_button.config(state="normal")

    def disconnect(self):
        global ser, connected

        if ser is not None:
            ser.close()
            connected = False

            # Update button states
            self.connect_button.config(state="normal")
            self.disconnect_button.config(state="disabled")
            # sort_button.config(state="disabled")
            # visualize_button.config(state="disabled")

            # Display disconnection status
            # data_text.insert(tk.END, "Disconnected from ESP32\n")
            messagebox.showinfo("Disconnected", message="Disconnected from components")

    def performance(self):
        perfomance_status = True
        for widget in self.error_frame.winfo_children():
            widget.destroy()
        if perfomance_status:
            self.error_frame.grid(row=2, column=0, padx=20, pady=10)
            path = "C:/Users/ASUS/Desktop/Yolo/perfomance.xlsx"
            workbook = openpyxl.load_workbook(path)
            sheet = workbook.active
            list_values = list(sheet.values)
            print(list_values)

            cols = list_values[0]
            tree = ttk.Treeview(self.error_frame, column=cols, show="headings")
            for col_name in cols:
                tree.heading(col_name, text=col_name)
            tree.grid()  # expand=True, fill='y')

            for value_tuple in list_values[1:]:
                tree.insert('', tkinter.END, values=value_tuple)


    def reset(self):
        global ser, connected

        if ser is not None:
            ser.close()
            connected = False

            # Update button states
            self.connect_button.config(state="normal")
            self.disconnect_button.config(state="disabled")
            #self.port_number_entry.set("")

            # sort_button.config(state="disabled")
            # visualize_button.config(state="disabled")

            # Display disconnection status
            # data_text.insert(tk.END, "Disconnected from ESP32\n")

        history_status = False
        help_status = False
        perfmance_status = False

        for widget in self.error_frame.winfo_children():
            widget.destroy()
        self.error_frame.grid_forget()




    def help(self):
        help_status = True
        for widget in self.error_frame.winfo_children():
            widget.destroy()
        if help_status == True:
            self.error_frame.grid(row=2, column=0, padx=20, pady=10)

            path = "C:/Users/ASUS/Desktop/Yolo/Error_List.xlsx"
            workbook = openpyxl.load_workbook(path)
            sheet = workbook.active
            list_values = list(sheet.values)
            print(list_values)

            cols = list_values[0]
            tree = ttk.Treeview(self.error_frame, column=cols, show="headings")
            for col_name in cols:
                tree.heading(col_name, text=col_name)
            tree.grid()  # expand=True, fill='y')

            for value_tuple in list_values[1:]:
                tree.insert('', tkinter.END, values=value_tuple)

    def history(self):
        history_status = True
        for widget in self.error_frame.winfo_children():
            widget.destroy()
        if history_status:
            self.error_frame.grid(row=2, column=0, padx=20, pady=10)
            path = "C:/Users/ASUS/Desktop/Yolo/Error_Encountered.xlsx"
            workbook = openpyxl.load_workbook(path)
            sheet = workbook.active
            list_values = list(sheet.values)
            print(list_values)

            cols = list_values[0]
            tree = ttk.Treeview(self.error_frame, column=cols, show="headings")
            for col_name in cols:
                tree.heading(col_name, text=col_name)
            tree.grid()  # expand=True, fill='y')

            for value_tuple in list_values[1:]:
                tree.insert('', tkinter.END, values=value_tuple)



    def close_maindisplay(self):
        for widget in self.winfo_children():
            widget.destroy()
        self.destroy()
        root.destroy()
        #WelcomeWindow(self.master)

    def backlog(self):
        for widget in self.winfo_children():
            widget.destroy()
        self.destroy()
        WelcomeWindow(self.master)




root = tkinter.Tk()
root.eval('tk::PlaceWindow . center')
WelcomeWindow(root)
root.mainloop()