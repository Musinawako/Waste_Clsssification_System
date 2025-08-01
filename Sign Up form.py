import tkinter
from tkinter import Tk, ttk
from tkinter import ttk
from tkinter import messagebox
import openpyxl, xlrd
import os
import pathlib
from customtkinter import *

def save_data():
    accepted = accept_var.get()

    if accepted == "Accepted":
        # User info
        firstname = first_name_entry.get()
        lastname = last_name_entry.get()
        title = title_combobox.get()
        age = age_spinbox.get()
        reg = regnumber_entry.get()
        position = position_combobox.get()

        if firstname and lastname and title and age and reg and position:

            # Login Infor
            username = username_entry.get()
            password = password_entry.get()
            confirmed = conf_password_entry.get()

            if password == confirmed:
                messagebox.showinfo("Confirmed Password")

                filepath = "C:/Users/ASUS/Desktop/Yolo/data.xlsx"

                if not os.path.exists(filepath):
                    workbook = openpyxl.Workbook()
                    sheet = workbook.active
                    heading = ["First Name","Last Name","Title","Age", "Registration Number","Position",
                               "Username","Password"]
                    sheet.append(heading)
                    workbook.save(filepath)
                workbook = openpyxl.load_workbook(filepath)
                sheet = workbook.active
                sheet.append([firstname, lastname, title, age, reg, position, username, password])
                workbook.save(filepath)


            else:
                tkinter.messagebox.showwarning("Password does not match")

        else:
            tkinter.messagebox.showwarning(title="Error", message="All user information fields are required.")
    else:
        tkinter.messagebox.showwarning(title="Error", message="You have not accepted the terms")
def back():
    messagebox.showwarning("back")
def close_sign_up():
    tkinter.messagebox.showwarning("Exit?")

window = tkinter.Tk()
window.title("Automated Waste Sorting")
window.geometry("660x560")
window.resizable(False, False)
window.configure(bg="#326273")

#icon
# icon_image=tkinter.PhotoImage(file="battery.jpg")
# window.iconphoto(False, icon_image)


frame = tkinter.Frame(window)
frame.pack()
frame.configure(bg="#326273")

####Saving User Information
user_info_frame = tkinter.LabelFrame(frame, text = "User Information", font="arial13", bg="#326273", fg="#fff")
user_info_frame.grid(row = 0, column =0, padx = 20, pady = 10)

first_name_label = tkinter.Label(user_info_frame, text = "First Name", font="arial13", bg="#326273", fg="#fff")
first_name_label.grid(row = 0, column =0)
last_name_label = tkinter.Label(user_info_frame, text = "Last Name", font="arial13", bg="#326273", fg="#fff")
last_name_label.grid(row = 0, column=1)

first_name_entry = tkinter.Entry(user_info_frame, width=15, bd=1.5, font=20)
first_name_entry.grid(row=1, column=0)
last_name_entry = tkinter.Entry(user_info_frame, width=15, bd=1.5, font=20)
last_name_entry.grid(row=1, column=1)

title_label = tkinter.Label(user_info_frame, text = "Title", font="arial13", bg="#326273", fg="#fff")
title_label.grid(row =0, column=2)
title_combobox = ttk.Combobox(user_info_frame, values = ("Mr", "Mrs", "Ms", "Dr", "Eng", ""),
                              state="r", width=15,  font=20)
title_combobox.grid(row =1, column=2)
title_combobox.set("Mr")

age_label = tkinter.Label(user_info_frame, text = "Age", font="arial13", bg="#326273", fg="#fff")
age_label.grid(row=2, column =0 )
age_spinbox = ttk.Spinbox(user_info_frame, from_=18, to=100, increment = 1, width=15, font=20)
age_spinbox.grid(row=3, column=0)

regnumber_label = tkinter.Label(user_info_frame, text = "Registration Number", font="arial13", bg="#326273", fg="#fff")
regnumber_label.grid(row =2, column = 1)
regnumber_entry = tkinter.Entry(user_info_frame, width=15, bd=1.5, font=20)
regnumber_entry.grid(row = 3, column=1)

position_label = tkinter.Label(user_info_frame, text = "Position", font="arial13", bg="#326273", fg="#fff")
position_label.grid(row =2, column=2)
position_combobox = ttk.Combobox(user_info_frame, values = ("Operator", "Supervisor", "Manager", "Maintenance"),
                                 state="r", width=15, font=20)
position_combobox.grid(row = 3, column= 2)
position_combobox.set("Operator")

for widget in user_info_frame.winfo_children():
    widget.grid_configure(padx= 10, pady = 5)

#Login Information
login_frame = tkinter.LabelFrame(frame, text = "Login Information",  font="arial13", bg="#326273", fg="#fff")
login_frame.grid(row=1, column= 0, sticky ="news", padx =20 , pady =10)

username_label = tkinter.Label(login_frame, text= "Username", font="arial13", bg="#326273", fg="#fff")
username_label.grid(row = 1, column = 0)
username_entry = tkinter.Entry(login_frame, width=15, bd=1.5, font=20)
username_entry.grid(row =2, column =0)

password_label = tkinter.Label(login_frame, text = "Password", font="arial13", bg="#326273", fg="#fff")
password_label.grid(row = 1, column = 1)
password_entry = tkinter.Entry(login_frame, show="*", width=15, bd=1.5, font=20)
password_entry.grid(row=2, column =1)

conf_password_label = tkinter.Label(login_frame, text = "Confirm Password", font="arial13", bg="#326273", fg="#fff")
conf_password_label.grid(row = 1, column = 2)
conf_password_entry = tkinter.Entry(login_frame, show= "*", width=15, bd=1.5, font=20)
conf_password_entry.grid(row=2, column =2)

for widget in login_frame.winfo_children():
    widget.grid_configure(padx= 10, pady = 5)

# Accept terms
terms_frame = tkinter.LabelFrame(frame, text="Terms & Conditions",  font="arial13", bg="#326273", fg="#fff")
terms_frame.grid(row=2, column=0, sticky="news", padx=20, pady=10)

accept_var = tkinter.StringVar(value="Not Accepted")
terms_check = tkinter.Checkbutton(terms_frame, text="I accept the terms and conditions.",
                                  variable=accept_var, onvalue="Accepted", offvalue="Not Accepted",
                                  font="arial13", bg="#326273")
terms_check.grid(row=0, column=0)


# Button
button1 = tkinter.Button(frame, text="Save Data", command=save_data, font="ariel 13",
                         bg="#326273", fg="white", height =2)
button1.grid(row=3, column=0, sticky="news", padx=20, pady=10)

#Control buttons

button2 = tkinter.Button(frame, text="Back", command=back, font="ariel 13",
                         bg="#326273", fg="white", width=30, height =2)
button2.grid(row=4, column=0, sticky = "nes", padx=20, pady=10)

button3 = tkinter.Button(frame, text="Exit", command=close_sign_up, font="ariel 13",
                         bg="#326273", fg="white", width = 30, height =2)
button3.grid(row=4, column=0, sticky="nws", padx=20, pady=10)


window.mainloop()