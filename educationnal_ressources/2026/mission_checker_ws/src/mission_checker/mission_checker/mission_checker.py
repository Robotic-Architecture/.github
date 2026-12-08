import rclpy
from rclpy.node import Node

from std_msgs.msg import UInt8
from custom_msgs.srv import SetMode


class MissionManager(Node):

    def __init__(self):
        super().__init__('mission_manager')

        # Values must match the agent's "id" and world_file in the LOTUSim scenario JSON.
        self.declare_parameter('namespace', '')
        self.ns = self.get_parameter('namespace').value


        # Mode courant
        self.mode = UInt8()

        self.declare_parameter('initial_mode', 3)
        self.mode.data = self.get_parameter('initial_mode').value

        # Publisher du mode courant
        self.mode_pub = self.create_publisher(UInt8, f'{self.ns}/manager/mode',10)
        self.timer = self.create_timer(1.0, self.publish_mode_callback)

        # Service de changement de mode
        self.mode_srv = self.create_service(SetMode, f'{self.ns}/manager/set_mode',self.set_mode_callback)

        # Publication initiale
        self.mode_pub.publish(self.mode)

        self.get_logger().info(f'Mission Manager started - mode = {self.mode.data}')

    def set_mode_callback(self, request, response):

        self.mode.data = request.mode
        self.get_logger().info(f'Mode changed to {self.mode.data}')
        response.success = True

        return response

    def publish_mode_callback(self):
        self.mode_pub.publish(self.mode)


def main(args=None):

    rclpy.init(args=args)
    node = MissionManager()
    try: rclpy.spin(node)
    except KeyboardInterrupt: pass
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()