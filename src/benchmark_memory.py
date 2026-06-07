import time
import os
from PIL import Image
import numpy as np
import psutil  # for system memory info
import sys


# Function to load images until half the system memory is used
def memory_benchmark(input_image_path):
    # Load the image into memory once to get the size
    image = Image.open(input_image_path)
    img_array = np.array(image)
    image_size = img_array.nbytes  # Size of one instance of the image in bytes

    # Get system memory info
    mem = psutil.virtual_memory()
    half_memory_limit = mem.total // 2  # only use half of total RAM

    # Variables for benchmarking
    total_loaded = 0
    start_time = time.time()

    # List to hold the loaded images
    loaded_images = []

    try:
        # Keep loading the image until we reach the half-memory threshold
        while (total_loaded * image_size) < half_memory_limit:
            img_array = np.array(image)  # Load into memory
            loaded_images.append(img_array)  # Store in list
            total_loaded += 1
    finally:
        elapsed_time = time.time() - start_time
        print(f"Stopped at 50% memory usage threshold")
        print(f"Loaded {total_loaded} instances of the Clover into RAM in {elapsed_time:.2f} seconds.")
        print(f"Image size: {image_size / (1024 ** 2):.2f} MB per instance.")
        print(f"Total memory used: {total_loaded * image_size / (1024 ** 3):.2f} GB "
              f"({(total_loaded * image_size) / mem.total:.2%} of system RAM)")
        return total_loaded, elapsed_time


# Main function to execute the benchmark
def run_memory_benchmark(input_image_path):

    # Run the memory benchmark to load as many images as possible
    total_loaded, elapsed_time = memory_benchmark(input_image_path)



def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)


if __name__ == "__main__":
    input_image_path = resource_path("cat.jpg") # Replace with your actual cat image file path
    run_memory_benchmark(input_image_path)
