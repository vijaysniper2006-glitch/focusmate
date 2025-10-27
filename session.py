import os
from datetime import datetime
import pandas as pd
import matplotlib.pyplot as plt

class FocusSession:
    def __init__(self, output_dir="focus_logs"):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)
        
        self.start_time = None
        self.end_time = None
        self.records = []
        self.last_log_time = None
        
        self.focused_seconds = 0
        self.distracted_seconds = 0
        self.current_focus_streak = 0
        self.longest_focus_streak = 0
        self.continuous_focused = 0
        self.continuous_distracted = 0
        self.breaks_suggested = 0

    def start(self):
        self.start_time = datetime.now()

    def end(self):
        self.end_time = datetime.now()

    def total_seconds(self):
        if not self.start_time or not self.end_time:
            return 0
        return int((self.end_time - self.start_time).total_seconds())

    def log(self, ts, focused, log_every_n_seconds=1):
        # ts must be float unix time or datetime
        if isinstance(ts, (float, int)):
            ts_dt = datetime.fromtimestamp(ts)
        else:
            ts_dt = ts
        
        if self.last_log_time:
            diff = (ts_dt - self.last_log_time).total_seconds()
            if diff < log_every_n_seconds:
                return
        
        self.last_log_time = ts_dt
        self.records.append((ts_dt, int(bool(focused))))
        
        if focused:
            self.focused_seconds += 1
            self.current_focus_streak += 1
            self.continuous_focused += 1
            self.continuous_distracted = 0
            if self.current_focus_streak > self.longest_focus_streak:
                self.longest_focus_streak = self.current_focus_streak
        else:
            self.distracted_seconds += 1
            self.current_focus_streak = 0
            self.continuous_distracted += 1
            self.continuous_focused = 0

    def focus_percentage(self):
        tot = self.focused_seconds + self.distracted_seconds
        return round(100.0 * self.focused_seconds / tot, 1) if tot else 0.0

    def generate_report(self):
        if not self.records:
            return None

        # Create DataFrame
        df = pd.DataFrame(self.records, columns=["timestamp", "focused"])
        
        # Save CSV
        csv_path = os.path.join(self.output_dir, f"focus_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
        df.to_csv(csv_path, index=False)

        # Plot focus timeline
        df['tsec'] = (df['timestamp'] - df['timestamp'].iloc[0]).dt.total_seconds()
        plt.figure(figsize=(10,3))
        plt.plot(df['tsec'], df['focused'], drawstyle='steps-post')
        plt.ylim(-0.1, 1.1)
        plt.yticks([0, 1], ["Distracted", "Focused"])
        plt.xlabel("Seconds from session start")
        plt.tight_layout()
        png_path = os.path.join(self.output_dir, f"focus_plot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png")
        plt.savefig(png_path)
        plt.close()

        # Summary text
        summary_lines = [
            f"Date: {datetime.now().strftime('%Y-%m-%d')}",
            f"Session Time: {self.total_seconds()} seconds",
            f"Focused Time: {self.focused_seconds} seconds ({self.focus_percentage()}%)",
            f"Distracted Time: {self.distracted_seconds} seconds",
            f"Breaks Suggested: {self.breaks_suggested}",
            f"Longest Focus Streak: {self.longest_focus_streak} seconds",
            f"Summary: {'Good consistency!' if self.focus_percentage() >= 70 else 'Try shorter study blocks and more frequent breaks.'}"
        ]
        txt_path = os.path.join(self.output_dir, f"focus_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")
        with open(txt_path, 'w') as f:
            f.write('\n'.join(summary_lines))

        return {"csv": csv_path, "plot": png_path, "summary": txt_path}


# Example usage:
# session = FocusSession()
# session.start()
# session.log(datetime.now(), focused=True)
# session.end()
# report_paths = session.generate_report()
# print(report_paths)
