
import csv
import os
import re
import threading
import time
from datetime import datetime

import serial
import rclpy
from rclpy.node import Node
from custom_msgs.msg import ArucosChecked


class MissionChecker(Node):
    def __init__(self):
        super().__init__('mission_checker')

        self.declare_parameter('team_name', 'Team')
        self.declare_parameter('port', '/dev/ttyUSB0')
        self.declare_parameter('baudrate', 115200)
        self.declare_parameter('csv_path', '~/mission_results.csv')

        self.team_name = self.get_parameter('team_name').value
        self.port = self.get_parameter('port').value
        self.baudrate = self.get_parameter('baudrate').value
        self.csv_path = os.path.expanduser(self.get_parameter('csv_path').value)

        if not re.fullmatch(r'[A-Za-z0-9_-]+', self.team_name):
            raise ValueError('team_name must be a single word')

        self.serial_port = serial.Serial(self.port, self.baudrate, timeout=0.1)

        self.states = [False] * 12
        self.previous_states = [False] * 12
        self.lock = threading.Lock()

        self.trial_started = False
        self.trial_completed = False
        self.t0 = None
        self.tf = None
        self.t0_monotonic = None
        self.tf_monotonic = None

        os.makedirs(os.path.dirname(self.csv_path) or '.', exist_ok=True)

        if not os.path.exists(self.csv_path):
            with open(self.csv_path, 'w', newline='') as f:
                csv.writer(f).writerow([
                    'team', 'trial', 't0', 'tf', 'duration_s'
                ])

        self.trial_number = self.get_last_trial_number() + 1

        self.publisher = self.create_publisher(
            ArucosChecked,
            '/aruco_checked',
            10
        )

        self.publish_timer = self.create_timer(0.5, self.publish_states)

        self.running = True
        self.serial_thread = threading.Thread(
            target=self.read_serial,
            daemon=True
        )
        self.serial_thread.start()

        self.get_logger().info(
            f'Mission checker started: team={self.team_name}, port={self.port}'
        )

    def get_last_trial_number(self):
        if not os.path.exists(self.csv_path):
            return 0

        last_trial = 0
        with open(self.csv_path, 'r', newline='') as f:
            for row in csv.DictReader(f):
                if row['team'] == self.team_name:
                    last_trial = max(last_trial, int(row['trial']))
        return last_trial

    def read_serial(self):
        while self.running and rclpy.ok():
            try:
                raw_data = self.serial_port.readline()
                if not raw_data:
                    continue

                data = raw_data.decode('ascii', errors='ignore').strip()

                if not re.fullmatch(r'[01]{12}', data):
                    continue

                self.process_states([bit == '1' for bit in data])

            except serial.SerialException as e:
                self.get_logger().error(f'USB error: {e}')
                break
            except Exception as e:
                self.get_logger().error(f'Error: {e}')

    def process_states(self, new_states):
        with self.lock:
            self.previous_states = self.states.copy()
            self.states = new_states.copy()

            rising_edges = [
                not previous and current
                for previous, current in zip(self.previous_states, self.states)
            ]

            if not self.trial_started and any(rising_edges):
                self.trial_started = True
                self.t0_monotonic = time.monotonic()
                self.t0 = datetime.now().isoformat(timespec='milliseconds')
                self.get_logger().info(f'Trial {self.trial_number} started: {self.t0}')

            if self.trial_started and not self.trial_completed and all(self.states):
                self.trial_completed = True
                self.tf_monotonic = time.monotonic()
                self.tf = datetime.now().isoformat(timespec='milliseconds')
                self.save_trial()
                self.trial_number += 1

            if self.trial_completed and not all(self.states):
                self.trial_started = False
                self.trial_completed = False
                self.t0 = None
                self.tf = None
                self.t0_monotonic = None
                self.tf_monotonic = None
                self.get_logger().info('Ready for next trial')

    def save_trial(self):
        duration = self.tf_monotonic - self.t0_monotonic

        with open(self.csv_path, 'a', newline='') as f:
            csv.writer(f).writerow([
                self.team_name,
                self.trial_number,
                self.t0,
                self.tf,
                f'{duration:.3f}'
            ])

        self.get_logger().info(
            f'Trial {self.trial_number} completed: {duration:.3f} s'
        )

    def publish_states(self):
        with self.lock:
            states = self.states.copy()

        msg = ArucosChecked()
        for i, state in enumerate(states, start=1):
            setattr(msg, f'aruco{i}', state)

        self.publisher.publish(msg)

    def destroy_node(self):
        self.running = False

        if hasattr(self, 'serial_thread'):
            self.serial_thread.join(timeout=1.0)

        if hasattr(self, 'serial_port') and self.serial_port.is_open:
            self.serial_port.close()

        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = MissionChecker()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
