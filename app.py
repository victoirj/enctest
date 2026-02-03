from flask import Flask, jsonify
from Crypto.Cipher import AES, ChaCha20
from Crypto.Random import get_random_bytes
import os
import time
import statistics

app = Flask(__name__)

# Configuration
DATA_DIR = "/data"
WRITE_COUNT = int(os.getenv("WRITE_COUNT", 10))
READ_COUNT = int(os.getenv("READ_COUNT", 10))
TEST_SIZES = [1024, 512*1024, 1024*1024]

os.makedirs(DATA_DIR, exist_ok=True)


def encrypt_aes(data, key):
    cipher = AES.new(key, AES.MODE_GCM)
    enc, tag = cipher.encrypt_and_digest(data)
    return cipher.nonce + tag + enc


def decrypt_aes(blob, key):
    nonce = blob[:16]
    tag = blob[16:32]
    enc = blob[32:]
    cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)
    return cipher.decrypt(enc)


def encrypt_chacha(data, key):
    cipher = ChaCha20.new(key=key)
    return cipher.nonce + cipher.encrypt(data)


def decrypt_chacha(blob, key):
    nonce = blob[:8]
    enc = blob[8:]
    cipher = ChaCha20.new(key=key, nonce=nonce)
    return cipher.decrypt(enc)


def benchmark(algorithm: str):
    encrypt_times = []
    write_times = []
    read_times = []
    decrypt_times = []

    for size in TEST_SIZES:
        data = get_random_bytes(size)

        for i in range(WRITE_COUNT):
            file_path = os.path.join(DATA_DIR, f"{algorithm}_{size}_{i}.bin")
            key = get_random_bytes(32)

            # -------- ENCRYPT --------
            if algorithm == "aes":
                start = time.time()
                enc_data = encrypt_aes(data, key)
                encrypt_times.append(time.time() - start)
            elif algorithm == "chacha":
                start = time.time()
                enc_data = encrypt_chacha(data, key)
                encrypt_times.append(time.time() - start)
            else:
                enc_data = data
                encrypt_times.append(0)

            # -------- WRITE --------
            start = time.time()
            with open(file_path, "wb") as f:
                f.write(enc_data)
            write_times.append(time.time() - start)

            # -------- READ --------
            start = time.time()
            with open(file_path, "rb") as f:
                read_data = f.read()
            read_times.append(time.time() - start)

            # -------- DECRYPT --------
            if algorithm == "aes":
                start = time.time()
                decrypt_aes(read_data, key)
                decrypt_times.append(time.time() - start)
            elif algorithm == "chacha":
                start = time.time()
                decrypt_chacha(read_data, key)
                decrypt_times.append(time.time() - start)
            else:
                decrypt_times.append(0)

            os.remove(file_path)

    # -------- TOTAL TIME (encrypt + write) --------
    total_write_encrypt = [e + w for e, w in zip(encrypt_times, write_times)]

    def stats(arr):
        if len(arr) <= 1:
            return {"avg": sum(arr), "stddev": 0, "total": sum(arr)}
        return {
            "avg": sum(arr) / len(arr),
            "stddev": statistics.stdev(arr),
            "total": sum(arr)
        }

    return {
        "algorithm": algorithm.upper(),
        "results": {
            "sizes_bytes": TEST_SIZES,
            "writes": WRITE_COUNT,
            "reads": READ_COUNT,

            "encrypt": stats(encrypt_times),
            "write": stats(write_times),
            "read": stats(read_times),
            "decrypt": stats(decrypt_times),

            "total_encrypt_plus_write": stats(total_write_encrypt)
        }
    }


@app.route("/aes")
def aes():
    return jsonify(benchmark("aes"))


@app.route("/chacha")
def chacha():
    return jsonify(benchmark("chacha"))


@app.route("/raw")
def raw():
    return jsonify(benchmark("raw"))


@app.route("/healthz")
def health():
    return "OK"


@app.route("/")
def live():
    return "Live"


print("Starting app... version=5", flush=True)
app.run(host="0.0.0.0", port=8080)

