from tkinter import *
from PIL import Image, ImageTk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import serial
import threading
import time

# Mở cổng serial Arduino
ser = serial.Serial('COM12', 115200, timeout=0.1)

windown = Tk()
windown.title("Giao diện điều khiển PID")
windown.geometry("1000x700")
windown.configure(background='white')

# Logo và tiêu đề
logo_left_img = Image.open("D:/Downloads/logotruong.png").resize((100, 120))
logo_left = ImageTk.PhotoImage(logo_left_img)
Label(windown, image=logo_left, bg='white').place(x=30, y=20)

Label(windown, text="BỘ GIÁO DỤC & ĐÀO TẠO", font=("Times New Roman", 16, "bold"), bg='white').pack()
Label(windown, text="TRƯỜNG ĐẠI HỌC SƯ PHẠM KỸ THUẬT TP.HCM", font=("Times New Roman", 16, "bold"), bg='white').pack()
Label(windown, text="KHOA ĐIỆN - ĐIỆN TỬ", font=("Times New Roman", 15), bg='white').pack()
Label(windown, text="MÔN: ĐỒ ÁN 2", font=("Times New Roman", 15), bg='white').pack()
Label(windown, text="ĐỀ TÀI: THIẾT KẾ BỘ ĐIỀU KHIỂN PID CHO HỆ BỒN NƯỚC ĐƠN CÂN BẰNG MỰC NƯỚC",
      font=("Times New Roman", 14), bg='white', wraplength=700, justify="center").pack(pady=(5, 0))

logo_right_img = Image.open("D:/Downloads/logokhoa.jpg").resize((120, 110))
logo_right = ImageTk.PhotoImage(logo_right_img)
Label(windown, image=logo_right, bg='white').place(x=840, y=25)

# Đồ thị
fig3, ax3 = plt.subplots(figsize=(6, 3))
ax3.set_title("Giá trị đặt và mực nước")
ax3.set_xlabel("Thời gian (s)")
ax3.set_ylabel("Giá trị")
ax3.set_ylim(-2, 20)
ax3.grid(True)
line_h_dat, = ax3.plot([], [], 'b-', label="Giá trị đặt (h_dat)")
line_level, = ax3.plot([], [], 'r-', label="Mực nước (level)")
ax3.legend()

canvas_frame = Frame(windown, bg='white')
canvas_frame.place(x=15, y=165, width=800, height=440)
canvas3 = FigureCanvasTkAgg(fig3, master=canvas_frame)
canvas3.get_tk_widget().pack(fill='both', expand=True)

# Dữ liệu
times = []
h_dat_values = []
level_values = []
output_values = []
error_values = []

running = False
thread = None
start_time = None

# Biến theo dõi logic
stable_time = None
min_overshoot_error = 0
pot_value = 0
current_setpoint = None
setpoint_change_time = None
exl_threshold = 0.02

# Biến giao diện
h_dat_var = StringVar(value="Giá trị đặt: 0")
output_var = StringVar(value="PWM: 0")
error_var = StringVar(value="Sai số: 0")
txl_var = StringVar(value="Txl: 0.00s")
pot_var = StringVar(value="POT: 0.00%")

Label(windown, textvariable=h_dat_var, font=("Arial", 14), bg='light gray', fg='black', width=15).place(x=800, y=300)
Label(windown, textvariable=output_var, font=("Arial", 14), bg='light gray', fg='black', width=10).place(x=800, y=350)
Label(windown, textvariable=error_var, font=("Arial", 14), bg='light gray', fg='black', width=15).place(x=800, y=400)
Label(windown, textvariable=txl_var, font=("Arial", 14), bg='light gray', fg='black', width=15).place(x=800, y=450)
Label(windown, textvariable=pot_var, font=("Arial", 14), bg='light gray', fg='black', width=15).place(x=800, y=500)

# Hàm đọc dữ liệu từ Arduino
def read_serial():
    global running, start_time, setpoint_change_time, current_setpoint
    global stable_time, min_overshoot_error, pot_value
    while running:
        try:
            line = ser.readline().decode('utf-8').strip()
            if not line.startswith("data:"):
                continue
            parts = line.split(":")[1].split(",")
            if len(parts) != 4:
                continue

            h_htai = float(parts[0])
            h_kalman = float(parts[1])
            h_dat = float(parts[2])
            output = float(parts[3])
            error = h_dat - h_kalman

            now = time.time() - start_time  # thời gian tính từ lúc bắt đầu chương trình

            # Nếu setpoint thay đổi -> ghi lại thời gian thay đổi
            if current_setpoint != h_dat:
                current_setpoint = h_dat
                setpoint_change_time = time.time()  # Thời gian thay đổi setpoint
                stable_time = None
                min_overshoot_error = 0
                pot_value = 0
                pot_var.set("POT: 0.00%")
                txl_var.set("Txl: 0.00s")

            # Thời gian từ lúc setpoint thay đổi
            time_since_setpoint_change = time.time() - setpoint_change_time

            times.append(now)
            h_dat_values.append(h_dat)
            level_values.append(h_kalman)
            output_values.append(output)
            error_values.append(error)

            h_dat_var.set(f"Giá trị đặt: {h_dat:.1f} cm")
            output_var.set(f"PWM: {int(output)}")
            error_var.set(f"Sai số: {error:.2f} cm")

            # Tính Txl
            if stable_time is None and abs(error) / h_dat <= exl_threshold:
                stable_time = time_since_setpoint_change
                txl_var.set(f"Txl: {stable_time:.2f}s")

            # Tính POT
            if error < min_overshoot_error:
                min_overshoot_error = error
                pot_value = abs(min_overshoot_error) / h_dat * 100
                pot_var.set(f"POT: {pot_value:.2f}%")

        except Exception as e:
            print("Lỗi đọc serial:", e)



# Cập nhật đồ thị
def update_plot():
    if times:
        ax3.set_xlim(0, 400)
        line_h_dat.set_data(times, h_dat_values)
        line_level.set_data(times, level_values)
        ax3.relim()       #Tự động điều chỉnh tỷ lệ đồ thị.
        ax3.autoscale_view() #Tự động điều chỉnh tỷ lệ đồ thị.
    canvas3.draw() # ve lai do thi 
    if running:
        windown.after(100, update_plot)

# START / STOP
def start_program():
    global running, thread, start_time, setpoint_change_time, current_setpoint
    if running:
        return
    running = True
    current_setpoint = None
    start_time = time.time()
    setpoint_change_time = start_time  # Ban đầu mốc thay đổi setpoint = lúc bắt đầu
    ser.write(b"START\n")
    thread = threading.Thread(target=read_serial, daemon=True)
    thread.start()
    update_plot()



def stop_program():
    global running
    if not running:
        return
    running = False
    ser.write(b"STOP\n")

# Nút điều khiển
Button(windown, text="START", font=("Arial", 14, "bold"), bg="green", fg="white", command=start_program).place(x=730, y=630)
Button(windown, text="STOP", font=("Arial", 14, "bold"), bg="red", fg="white", command=stop_program).place(x=850, y=630)

# Thông tin sinh viên
info_frame = Frame(windown, bg='white')
info_frame.pack(side=LEFT, anchor='sw', padx=30, pady=20)
Label(info_frame, text="GVHD: PGS.TS NGÔ VĂN THUYÊN", font=("Times New Roman", 14), bg='white').pack(anchor='w')
Label(info_frame, text="SVTH: ĐOÀN VĂN SƠN", font=("Times New Roman", 14), bg='white').pack(anchor='w')
Label(info_frame, text="MSSV: 22151287", font=("Times New Roman", 14), bg='white').pack(anchor='w')

windown.mainloop()
