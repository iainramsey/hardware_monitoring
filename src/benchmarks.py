"""Consolidated hardware benchmarks. Each function accepts a progress callback."""
import math
import os
import time
from multiprocessing import Pool, cpu_count
from typing import Callable

ProgressCB = Callable[[str], None]


# ── Memory ────────────────────────────────────────────────────────────────────

def run_memory(progress: ProgressCB = print) -> None:
    try:
        import numpy as np
        import psutil
    except ImportError as e:
        progress(f"[memory] skipped — missing dependency: {e}")
        return

    progress("[memory] Starting...")
    mem = psutil.virtual_memory()
    target = mem.total // 2
    chunk = 100 * 1024 * 1024  # 100 MB slabs
    arrays, total, start = [], 0, time.time()
    try:
        while total < target:
            arrays.append(np.zeros(chunk // 8, dtype=np.float64))
            total += chunk
    finally:
        elapsed = time.time() - start
        progress(
            f"[memory] Allocated {total / 1024**3:.2f} GB in {elapsed:.2f}s "
            f"({total / mem.total:.1%} of {mem.total / 1024**3:.1f} GB RAM)"
        )


# ── Prime ─────────────────────────────────────────────────────────────────────

def _is_prime(n: int) -> bool:
    if n <= 1:
        return False
    for i in range(2, int(math.sqrt(n)) + 1):
        if n % i == 0:
            return False
    return True


def _count_range(start: int, end: int) -> int:
    return sum(1 for n in range(start, end) if _is_prime(n))


def run_prime(duration: int = 10, progress: ProgressCB = print) -> None:
    progress(f"[prime] Single-core for {duration}s...")
    count, n, start = 0, 2, time.time()
    while time.time() - start < duration:
        if _is_prime(n):
            count += 1
        n += 1
    progress(f"[prime] Single-core: {count} primes in {time.time() - start:.2f}s")

    ncpu = max(1, cpu_count() - 2)
    progress(f"[prime] Multi-core ({ncpu} workers) for {duration}s...")
    pool = Pool(processes=ncpu)
    total, offset, chunk, start = 0, 0, 10_000, time.time()
    while time.time() - start < duration:
        ranges = [(offset + i * chunk, offset + (i + 1) * chunk) for i in range(ncpu)]
        total += sum(pool.starmap(_count_range, ranges))
        offset += ncpu * chunk
    pool.close()
    pool.join()
    progress(f"[prime] Multi-core: {total} primes in {time.time() - start:.2f}s")


# ── Storage ───────────────────────────────────────────────────────────────────

def run_storage(progress: ProgressCB = print, total_bytes: int = 512 * 1024 * 1024) -> None:
    path = "/tmp/hw_storage_bench.bin"
    chunk = 4 * 1024 * 1024  # 4 MB chunks
    data = os.urandom(chunk)

    progress(f"[storage] Write benchmark ({total_bytes // 1024**2} MB)...")
    written, start = 0, time.time()
    with open(path, "wb") as f:
        while written < total_bytes:
            f.write(data)
            written += chunk
    elapsed = time.time() - start
    progress(
        f"[storage] Wrote {written / 1024**3:.2f} GB in {elapsed:.2f}s "
        f"→ {written / 1024**3 / elapsed:.3f} GB/s"
    )

    progress("[storage] Read benchmark...")
    read_bytes, start = 0, time.time()
    with open(path, "rb") as f:
        while buf := f.read(chunk):
            read_bytes += len(buf)
    elapsed = time.time() - start
    progress(
        f"[storage] Read {read_bytes / 1024**3:.2f} GB in {elapsed:.2f}s "
        f"→ {read_bytes / 1024**3 / elapsed:.3f} GB/s"
    )
    os.remove(path)


# ── MNIST ─────────────────────────────────────────────────────────────────────

def run_mnist(dataset_size: int = 60_000, progress: ProgressCB = print) -> None:
    try:
        import torch
        import torch.nn as nn
        import torch.optim as optim
        import torchvision
        import torchvision.transforms as transforms
        from torch.utils.data import Subset
    except ImportError as e:
        progress(f"[mnist] skipped — missing dependency: {e}")
        return

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    progress(f"[mnist] Device: {device}")

    transform = transforms.Compose([
        transforms.ToTensor(), transforms.Normalize((0.5,), (0.5,))
    ])
    trainset = torchvision.datasets.MNIST(root="./data", train=True, download=True, transform=transform)
    trainset = Subset(trainset, list(range(min(dataset_size, len(trainset)))))
    loader = torch.utils.data.DataLoader(trainset, batch_size=64, shuffle=True)

    class _CNN(nn.Module):
        def __init__(self):
            super().__init__()
            self.conv1 = nn.Conv2d(1, 32, 3, padding=1)
            self.conv2 = nn.Conv2d(32, 64, 3, padding=1)
            self.fc1 = nn.Linear(64 * 7 * 7, 128)
            self.fc2 = nn.Linear(128, 10)

        def forward(self, x):
            x = torch.relu(self.conv1(x))
            x = torch.max_pool2d(x, 2)
            x = torch.relu(self.conv2(x))
            x = torch.max_pool2d(x, 2)
            return self.fc2(torch.relu(self.fc1(x.flatten(1))))

    model = _CNN().to(device)
    optimizer = optim.Adam(model.parameters(), lr=0.001)
    criterion = nn.CrossEntropyLoss()

    progress(f"[mnist] Training on {len(trainset)} images...")
    start = time.time()
    for inputs, labels in loader:
        inputs, labels = inputs.to(device), labels.to(device)
        optimizer.zero_grad()
        criterion(model(inputs), labels).backward()
        optimizer.step()
    elapsed = time.time() - start

    testset = torchvision.datasets.MNIST(root="./data", train=False, download=True, transform=transform)
    testloader = torch.utils.data.DataLoader(testset, batch_size=64)
    model.eval()
    correct = total = 0
    with torch.no_grad():
        for inputs, labels in testloader:
            inputs, labels = inputs.to(device), labels.to(device)
            _, predicted = torch.max(model(inputs), 1)
            total += labels.size(0)
            correct += (predicted == labels).sum().item()

    progress(
        f"[mnist] Trained {len(trainset)} images in {elapsed:.2f}s, "
        f"accuracy: {100 * correct / total:.1f}%"
    )


# ── All ───────────────────────────────────────────────────────────────────────

def run_all(progress: ProgressCB = print) -> None:
    for fn in (run_memory, run_prime, run_storage, run_mnist):
        try:
            fn(progress=progress)
        except Exception as e:
            progress(f"[error] {fn.__name__}: {e}")
