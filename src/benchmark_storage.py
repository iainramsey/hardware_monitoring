import time
import os
from PIL import Image
import sys

# Function to perform write benchmark for the image multiple times
def write_image_benchmark(input_image_path, output_image_path, total_data_size):
    total_written = 0
    clover_instances = 0
    start_time = time.time()

    while total_written < total_data_size:
        image = Image.open(input_image_path)
        image.save(output_image_path)  # Write the image to disk
        total_written += os.path.getsize(output_image_path)
        clover_instances += 1

    write_time = time.time() - start_time
    write_speed = total_written / (1024 ** 3) / write_time  # GB/s
    print(f"Wrote {clover_instances} instances of Clover ({total_written / (1024 ** 3):.2f} GB) at a speed of {write_speed:.2f} GB/s (Time taken: {write_time:.2f} seconds)")

# Function to perform read benchmark for the image multiple times
def read_image_benchmark(output_image_path, total_data_size):
    total_read = 0
    clover_instances = 0
    start_time = time.time()

    while total_read < total_data_size:
        image = Image.open(output_image_path)
        # image.show()  # Optionally display the image (comment this out if you don't need to display)
        total_read += os.path.getsize(output_image_path)
        clover_instances += 1

    read_time = time.time() - start_time
    read_speed = total_read / (1024 ** 3) / read_time  # GB/s
    print(f"Read {clover_instances} instances of Clover ({total_read / (1024 ** 3):.2f} GB) at a speed of {read_speed:.2f} GB/s (Time taken: {read_time:.2f} seconds)")

# Main image benchmark function
def image_benchmark(input_image_path, output_image_path, total_data_size):
    # Perform write benchmark
    write_image_benchmark(input_image_path, output_image_path, total_data_size)

    # Perform read benchmark
    read_image_benchmark(output_image_path, total_data_size)

    # Clean up the test file
    os.remove(output_image_path)
    print(f"Test image '{output_image_path}' has been deleted.")

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

if __name__ == "__main__":
    # Path to your cat image
    input_image_path = resource_path("cat.jpg")  # Replace with your actual cat image file path

    # Path where the image will be written
    output_image_path = "cat_benchmark_test.jpg"

    # Total data size to be written/read (1 GB to 2 GB)
    total_data_size = 0.5 * 1024 ** 3  # 2 GB (adjust this value to get 1-2 GB)

    # Run the image benchmark
    image_benchmark(input_image_path, output_image_path, total_data_size)
