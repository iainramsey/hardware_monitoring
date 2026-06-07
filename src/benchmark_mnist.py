import torch
import torch.nn as nn
import torch.optim as optim
import torchvision
import torchvision.transforms as transforms
import time
from torch.utils.data import Subset

# Define a simple CNN model for MNIST classification
class SimpleCNN(nn.Module):
    def __init__(self):
        super(SimpleCNN, self).__init__()
        self.conv1 = nn.Conv2d(1, 32, kernel_size=3, stride=1, padding=1)
        self.conv2 = nn.Conv2d(32, 64, kernel_size=3, stride=1, padding=1)
        self.fc1 = nn.Linear(64 * 7 * 7, 128)
        self.fc2 = nn.Linear(128, 10)  # 10 classes for MNIST digits

    def forward(self, x):
        x = torch.relu(self.conv1(x))
        x = torch.max_pool2d(x, 2)
        x = torch.relu(self.conv2(x))
        x = torch.max_pool2d(x, 2)
        x = x.flatten(1)  # Flatten all dimensions except batch size
        x = torch.relu(self.fc1(x))
        x = self.fc2(x)
        return x

# Function to evaluate the model's accuracy on the test set
def evaluate_accuracy(model, testloader, device):
    model.eval()  # Set the model to evaluation mode
    correct = 0
    total = 0
    with torch.no_grad():  # No need to compute gradients for evaluation
        for inputs, labels in testloader:
            inputs, labels = inputs.to(device), labels.to(device)
            outputs = model(inputs)
            _, predicted = torch.max(outputs.data, 1)
            total += labels.size(0)
            correct += (predicted == labels).sum().item()
    accuracy = 100 * correct / total
    return accuracy

# Function to train on MNIST and benchmark the time
def benchmark_mnist(batch_size=64, learning_rate=0.001, dataset_size=None):
    # Set up the device to use (CUDA if available, else CPU)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Device used (GPU vs. CPU): {device}")

    # Download and transform the MNIST dataset
    transform = transforms.Compose([transforms.ToTensor(), transforms.Normalize((0.5,), (0.5,))])
    trainset = torchvision.datasets.MNIST(root='./data', train=True, download=True, transform=transform)

    # If dataset_size is specified, take a subset of the training set
    if dataset_size is not None:
        indices = list(range(dataset_size))
        trainset = Subset(trainset, indices)

    trainloader = torch.utils.data.DataLoader(trainset, batch_size=batch_size, shuffle=True)

    # Initialize the model, loss function, and optimizer
    model = SimpleCNN().to(device)
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(model.parameters(), lr=learning_rate)

    # Start measuring time
    start_time = time.time()

    # Training loop
    for inputs, labels in trainloader:
        inputs, labels = inputs.to(device), labels.to(device)
        
        # Zero the gradients
        optimizer.zero_grad()
        
        # Forward pass
        outputs = model(inputs)
        
        # Compute the loss
        loss = criterion(outputs, labels)
        
        # Backward pass and optimization
        loss.backward()
        optimizer.step()

    # Calculate time taken for training
    time_taken = time.time() - start_time

    # After training, evaluate the model's accuracy on the test set
    testset = torchvision.datasets.MNIST(root='./data', train=False, download=True, transform=transform)
    testloader = torch.utils.data.DataLoader(testset, batch_size=batch_size, shuffle=False)

    accuracy = evaluate_accuracy(model, testloader, device)
    
    return time_taken, accuracy

# Example usage
if __name__ == "__main__":

    # Run the benchmark for 10 seconds (adjustable)
    dataset_size = 60000  # Limit the training dataset size (optional)
    time_taken, accuracy = benchmark_mnist(dataset_size=dataset_size)
    print(f"Trained CNN model on 60k images from MNIST handwritten digit dataset in {time_taken:.4f} seconds")
    print(f"Test accuracy: {accuracy:.2f}%")
