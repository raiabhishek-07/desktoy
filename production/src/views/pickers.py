import customtkinter as ctk
import calendar
import datetime

class DatePicker(ctk.CTkToplevel):
    def __init__(self, parent, on_select):
        super().__init__(parent)
        self.on_select = on_select
        self.title("Select Date")
        self.geometry("320x380")
        self.attributes("-topmost", True)
        self.configure(fg_color="#1E1E2E")
        self.resizable(False, False)
        
        self.current_date = datetime.date.today()
        self.selected_date = None
        
        self.build_ui()
        
    def build_ui(self):
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=15, padx=15)
        
        btn_prev = ctk.CTkButton(header, text="<", width=35, height=35, command=self.prev_month, fg_color="#313244", hover_color="#45475A", text_color="#A6ACCD")
        btn_prev.pack(side="left")
        
        self.lbl_month = ctk.CTkLabel(header, text="", font=ctk.CTkFont(family="Roboto", size=18, weight="bold"), text_color="#CBA6F7")
        self.lbl_month.pack(side="left", expand=True)
        
        btn_next = ctk.CTkButton(header, text=">", width=35, height=35, command=self.next_month, fg_color="#313244", hover_color="#45475A", text_color="#A6ACCD")
        btn_next.pack(side="right")
        
        # Days Header
        days_frame = ctk.CTkFrame(self, fg_color="transparent")
        days_frame.pack(fill="x", padx=15)
        for i, day in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]):
            lbl = ctk.CTkLabel(days_frame, text=day, width=40, font=ctk.CTkFont(size=13, weight="bold"), text_color="#585B70")
            lbl.grid(row=0, column=i)
            
        # Calendar Grid
        self.cal_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.cal_frame.pack(fill="both", expand=True, padx=15, pady=10)
        
        self.update_calendar()
        
    def update_calendar(self):
        for widget in self.cal_frame.winfo_children():
            widget.destroy()
            
        year = self.current_date.year
        month = self.current_date.month
        self.lbl_month.configure(text=f"{calendar.month_name[month]} {year}")
        
        cal = calendar.monthcalendar(year, month)
        today = datetime.date.today()
        
        for row, week in enumerate(cal):
            for col, day in enumerate(week):
                if day != 0:
                    is_today = (year == today.year and month == today.month and day == today.day)
                    fg_color = "#89B4FA" if is_today else "#181825"
                    text_color = "#11111B" if is_today else "#A6ACCD"
                    hover = "#B4BEFE" if is_today else "#313244"
                    
                    btn = ctk.CTkButton(self.cal_frame, text=str(day), width=35, height=35, corner_radius=18, 
                                        fg_color=fg_color, text_color=text_color, hover_color=hover, font=ctk.CTkFont(size=14),
                                        command=lambda d=day: self.select_date(d))
                    btn.grid(row=row, column=col, padx=2, pady=2)
                    
    def prev_month(self):
        first = self.current_date.replace(day=1)
        prev_month = first - datetime.timedelta(days=1)
        self.current_date = prev_month
        self.update_calendar()
        
    def next_month(self):
        days_in_month = calendar.monthrange(self.current_date.year, self.current_date.month)[1]
        last = self.current_date.replace(day=days_in_month)
        next_month = last + datetime.timedelta(days=1)
        self.current_date = next_month
        self.update_calendar()
        
    def select_date(self, day):
        self.selected_date = self.current_date.replace(day=day)
        date_str = self.selected_date.strftime("%Y-%m-%d")
        if self.on_select:
            self.on_select(date_str)
        self.destroy()

class TimePicker(ctk.CTkToplevel):
    def __init__(self, parent, on_select, is_duration=False):
        super().__init__(parent)
        self.on_select = on_select
        self.is_duration = is_duration
        self.title("Set Time" if not is_duration else "Set Duration")
        self.geometry("280x300")
        self.attributes("-topmost", True)
        self.configure(fg_color="#1E1E2E")
        self.resizable(False, False)
        
        self.build_ui()
        
    def build_ui(self):
        ctk.CTkLabel(self, text="Set Time" if not self.is_duration else "Set Duration", font=ctk.CTkFont(family="Roboto", size=20, weight="bold"), text_color="#A6E3A1").pack(pady=(20, 10))
        
        # Simple digital clock display
        self.display_lbl = ctk.CTkLabel(self, text="12:00 AM" if not self.is_duration else "1h 0m", font=ctk.CTkFont(family="Roboto", size=32, weight="bold"), text_color="#CBA6F7")
        self.display_lbl.pack(pady=10)
        
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.pack(pady=10)
        
        if self.is_duration:
            self.hour_var = ctk.StringVar(value="1")
            self.min_var = ctk.StringVar(value="0")
            hours = [str(i) for i in range(0, 24)]
            mins = ["0", "15", "30", "45"]
            ctk.CTkOptionMenu(frame, values=hours, variable=self.hour_var, width=70, command=self.update_display).pack(side="left", padx=5)
            ctk.CTkLabel(frame, text="h").pack(side="left")
            ctk.CTkOptionMenu(frame, values=mins, variable=self.min_var, width=70, command=self.update_display).pack(side="left", padx=5)
            ctk.CTkLabel(frame, text="m").pack(side="left")
        else:
            self.hour_var = ctk.StringVar(value="12")
            self.min_var = ctk.StringVar(value="00")
            self.ampm_var = ctk.StringVar(value="AM")
            hours = [f"{i:02d}" for i in range(1, 13)]
            mins = [f"{i:02d}" for i in range(0, 60, 5)]
            ctk.CTkOptionMenu(frame, values=hours, variable=self.hour_var, width=65, command=self.update_display).pack(side="left", padx=2)
            ctk.CTkLabel(frame, text=":").pack(side="left")
            ctk.CTkOptionMenu(frame, values=mins, variable=self.min_var, width=65, command=self.update_display).pack(side="left", padx=2)
            ctk.CTkOptionMenu(frame, values=["AM", "PM"], variable=self.ampm_var, width=65, command=self.update_display).pack(side="left", padx=2)
        
        btn = ctk.CTkButton(self, text="Confirm", height=40, fg_color="#89B4FA", text_color="#11111B", hover_color="#B4BEFE", font=ctk.CTkFont(weight="bold"), command=self.confirm)
        btn.pack(pady=20)
        
    def update_display(self, _=None):
        h = self.hour_var.get()
        m = self.min_var.get()
        if self.is_duration:
            self.display_lbl.configure(text=f"{h}h {m}m")
        else:
            ap = getattr(self, "ampm_var").get()
            self.display_lbl.configure(text=f"{h}:{m} {ap}")
        
    def confirm(self):
        self.update_display()
        if self.on_select:
            self.on_select(self.display_lbl.cget("text"))
        self.destroy()
