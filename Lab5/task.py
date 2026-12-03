import sys
import time


REPEATING_TIME = 500_000_00


def main():
    result = 0
    for _ in range(REPEATING_TIME):
        if result > 1000:
            result -= 1
        else:
            result += 1
    return result


if __name__ == "__main__":
    start = time.time()
    main()
    elapsed = time.time() - start
    print(f"elapsed: {elapsed:.6f} s")
