import subprocess
import rclpy
from rclpy.node import Node
from rclpy.parameter import Parameter
from std_msgs.msg import String
from tf2_ros import Buffer, TransformListener, TransformException


class CupCarrier(Node):
    def __init__(self):
        super().__init__("cup_carrier", parameter_overrides=[
            Parameter("use_sim_time", Parameter.Type.BOOL, True)])
        self.carrying = False
        self.buffer = Buffer()
        self.listener = TransformListener(self.buffer, self)
        self.create_subscription(String, "/fetch/status", self.on_status, 10)
        self.create_timer(0.3, self.follow)
        self.get_logger().info("Cup carrier ready.")

    def move_cup(self, x, y, z):
        request = f'name: "cup", position: {{x: {x}, y: {y}, z: {z}}}'
        subprocess.run(
            ["gz", "service", "-s", "/world/default/set_pose",
             "--reqtype", "gz.msgs.Pose", "--reptype", "gz.msgs.Boolean",
             "--timeout", "1000", "--req", request],
            capture_output=True)

    def on_status(self, msg):
        if "NAVIGATING_TO_KITCHEN" in msg.data:
            self.carrying = False
            self.move_cup(-1.74, 2.5, 0.25)
        elif "OBJECT_PICKED_UP" in msg.data:
            self.carrying = True
            self.get_logger().info("Cup is on the robot.")
        elif "DELIVERED" in msg.data:
            self.follow()
            self.carrying = False
            self.get_logger().info("Cup delivered.")

    def follow(self):
        if not self.carrying:
            return
        try:
            t = self.buffer.lookup_transform("map", "base_link", rclpy.time.Time())
        except TransformException:
            return
        p = t.transform.translation
        self.move_cup(p.x, p.y, 0.35)


rclpy.init()
rclpy.spin(CupCarrier())
