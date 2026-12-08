#!/usr/bin/env python3
"""Test 2 servo tren Raspberry Pi 4 - quay trong khoang 80-90 do.

Chay:  python3 servo_test.py
Dung:  Ctrl+C
"""
from time import sleep

from gpiozero import AngularServo

PIN_A = 12
PIN_B = 13

# initial_angle=90: servo ve 90 do ngay khi khoi tao
servo_a = AngularServo(PIN_A, min_angle=0, max_angle=180, initial_angle=90,
                       min_pulse_width=0.0005, max_pulse_width=0.0025)
servo_b = AngularServo(PIN_B, min_angle=0, max_angle=180, initial_angle=90,
                       min_pulse_width=0.0005, max_pulse_width=0.0025)


def move(angle_a, angle_b, delay=0.6):
    servo_a.angle = angle_a
    servo_b.angle = angle_b
    sleep(delay)


try:
    print("Giu o 90 do")
    move(90, 90, 1.5)   # cho servo on dinh o 90 truoc khi quay

    print("Test tung servo")
    for name, s in ((f"GPIO{PIN_A}", servo_a), (f"GPIO{PIN_B}", servo_b)):
        print(f"  {name}: 90 -> 80 -> 90")
        for a in (90, 80, 90):
            s.angle = a
            sleep(0.8)

    print("Quet muot ca hai servo (Ctrl+C de dung)")
    while True:
        for a in range(80, 91):
            move(a, 170 - a, 0.05)   # 2 servo quay nguoc chieu nhau
        for a in range(90, 79, -1):
            move(a, 170 - a, 0.05)

except KeyboardInterrupt:
    print("\nDung. Ve 90 do.")
    move(90, 90, 0.8)
finally:
    servo_a.detach()
    servo_b.detach()
    servo_a.close()
    servo_b.close()