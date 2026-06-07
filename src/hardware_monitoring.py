import sys
import psutil
import subprocess
from PySide6.QtCore import QTimer, QThread, Signal, Qt
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QTextEdit, QLabel
)
from PySide6.QtGui import QPixmap
import pyqtgraph as pg
import torch
import time


# Function to get CPU temperature
def get_cpu_temp():
    try:
        temp = subprocess.check_output("sensors | grep 'Tctl' | awk '{print $2}'", shell=True)
        return float(temp.decode().strip().replace('°C', ''))
    except Exception:
        return None


# Function to get GPU temperature (AMD)
def get_gpu_temp():
    try:
        gpu_temp = subprocess.check_output("sensors | grep 'edge' | awk '{print $2}'", shell=True)
        return float(gpu_temp.decode().strip().replace('°C', ''))
    except Exception:
        return None


# Function to get M.2 temperature
def get_m2_temp():
    try:
        gpu_temp = subprocess.check_output("sensors | grep 'Composite' | awk '{print $2}'", shell=True)
        return float(gpu_temp.decode().strip().replace('°C', ''))
    except Exception:
        return None


def run_external_benchmark(script_path):
    print(f"Starting {script_path}...")
    try:
        result = subprocess.run(
            ["python", script_path],
            capture_output=True,
            text=True,
            check=True
        )
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        return f"Error running {script_path}: {e.stderr}"


# Worker thread to run the GPU benchmark without blocking the GUI
class BenchmarkThread(QThread):
    progress = Signal(str)   # emits log updates for each script
    finished = Signal()      # emits when all scripts are done

    def run(self):
        scripts = [
            "benchmark_memory.py",
            "benchmark_mnist.py",
            "benchmark_prime.py",
            "benchmark_storage.py",
        ]

        for script in scripts:
            self.progress.emit(f"Starting {script}...")
            output = run_external_benchmark(script)
            log_entry = f"--- {script} ---\n{output}\n"
            self.progress.emit(log_entry)

        self.finished.emit()


# Main GUI class
class TempGraphApp(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("CPU & GPU Temp Monitoring")

        # Main horizontal layout: graph (left) + right panel (right)
        main_layout = QHBoxLayout(self)

        # LEFT: Graph section
        graph_layout = QVBoxLayout()
        self.plot_widget = pg.PlotWidget(title="Temperatures Over Time")
        self.plot_widget.setLabel('left', 'Temperature (°C)')
        self.plot_widget.setLabel('bottom', 'Time (s)')
        graph_layout.addWidget(self.plot_widget)
        main_layout.addLayout(graph_layout, 2)  # left takes ~2/3 width

        # Graph curves
        self.cpu_curve = self.plot_widget.plot([], [], pen=pg.mkPen('r', width=3), name="CPU Temp")
        self.gpu_curve = self.plot_widget.plot([], [], pen=pg.mkPen('b', width=3), name="GPU Temp")
        self.m2_curve = self.plot_widget.plot([], [], pen=pg.mkPen('g', width=3), name="M.2 Temp")
        self.plot_widget.addLegend()

        # RIGHT: Benchmark + log + cat
        right_layout = QVBoxLayout()

        # Benchmark button
        self.benchmark_button = QPushButton("Start System Benchmark")
        self.benchmark_button.clicked.connect(self.start_benchmark)
        right_layout.addWidget(self.benchmark_button)

        # Runtime label
        self.runtime_label = QLabel("Elapsed time: 0.0s")
        right_layout.addWidget(self.runtime_label)

        # Log viewer
        self.log_viewer = QTextEdit()
        self.log_viewer.setReadOnly(True)
        right_layout.addWidget(self.log_viewer, 3)

        # Cat image
        self.cat_label = QLabel()
        pixmap = QPixmap("cat.jpg")
        if not pixmap.isNull():
            self.cat_label.setPixmap(pixmap.scaled(250, 250, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        right_layout.addWidget(self.cat_label, alignment=Qt.AlignCenter)

        main_layout.addLayout(right_layout, 1)  # right takes ~1/3 width

        # Data containers
        self.cpu_data, self.gpu_data, self.m2_data, self.time_data = [], [], [], []

        # Timer for temp updates
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_graphs)
        self.timer.start(1000)

        # Benchmark runtime tracking
        self.runtime_timer = QTimer(self)
        self.runtime_timer.timeout.connect(self.update_runtime)
        self.start_time = None

    def update_graphs(self):
        cpu_temp = get_cpu_temp()
        gpu_temp = get_gpu_temp()
        m2_temp = get_m2_temp()

        if cpu_temp is not None and gpu_temp is not None and m2_temp is not None:
            self.cpu_data.append(cpu_temp)
            self.gpu_data.append(gpu_temp)
            self.m2_data.append(m2_temp)
            self.time_data.append(len(self.time_data))

            self.cpu_curve.setData(self.time_data, self.cpu_data)
            self.gpu_curve.setData(self.time_data, self.gpu_data)
            self.m2_curve.setData(self.time_data, self.m2_data)

    def start_benchmark(self):
        self.log_viewer.clear()

        # disable button while running
        self.benchmark_button.setEnabled(False)

        # start runtime timer
        self.start_time = time.time()
        self.runtime_label.setText("Elapsed time: 0.0s")
        self.runtime_timer.start(100)  # update every 100ms

        self.benchmark_thread = BenchmarkThread()
        self.benchmark_thread.progress.connect(self.update_log)
        self.benchmark_thread.finished.connect(self.benchmark_finished)
        self.benchmark_thread.start()

    def update_log(self, log_entry):
        self.log_viewer.append(log_entry)
        # Auto-scroll to bottom
        self.log_viewer.verticalScrollBar().setValue(
            self.log_viewer.verticalScrollBar().maximum()
        )

    def update_runtime(self):
        if self.start_time is not None:
            elapsed = time.time() - self.start_time
            self.runtime_label.setText(f"Elapsed time: {elapsed:.1f}s")

    def benchmark_finished(self):
        self.runtime_timer.stop()
        self.log_viewer.append("\n✅ All benchmarks finished!")
        self.benchmark_button.setEnabled(True)


# Main entry point
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = TempGraphApp()
    window.show()
    sys.exit(app.exec())
