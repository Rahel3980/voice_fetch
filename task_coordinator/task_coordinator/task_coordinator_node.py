import json

import rclpy
from rclpy.node import Node
from std_msgs.msg import String

import os
import yaml

import math

from geometry_msgs.msg import PoseStamped
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionClient


ALLOWED_OBJECTS = {"cup", "bottle", "book", "box"}
ALLOWED_LOCATIONS = {
    "kitchen",
    "living_room",
    "bedroom",
    "dining_room"
}


class TaskCoordinatorNode(Node):

    def __init__(self):
        super().__init__("task_coordinator")
        
        self.declare_parameter(
            "locations_file",
            os.path.expanduser("~/projects/voice_fetch/config/locations.yaml"),
        )
        
        self.locations = self.load_locations(
            self.get_parameter("locations_file").value
        )

        self.task_subscription = self.create_subscription(
            String,
            "/fetch/task",
            self.handle_task,
            10
        )

        self.status_publisher = self.create_publisher(
            String,
            "/fetch/status",
            10
        )
        
        self.nav_client = ActionClient(self, NavigateToPose, "navigate_to_pose")
        self.current_task = None

        self.get_logger().info("Task Coordinator ready.")

    def publish_status(self, status):
        message = String()
        message.data = status
        self.status_publisher.publish(message)

        self.get_logger().info(f"Status: {status}")

    def handle_task(self, message):
        self.get_logger().info(f"Received task: {message.data}")

        try:
            task = json.loads(message.data)
            self.validate_task(task)

            self.publish_status("TASK_ACCEPTED")

            self.get_logger().info(
                f"Task accepted: Fetch {task['object']} "
                f"from {task['source_location']} "
                f"and deliver to {task['destination']}."
            )

            source_pose = self.locations[task["source_location"]]
            self.get_logger().info(f"Source pose: {source_pose}")

            self.publish_status("TASK_READY")
            self.navigate(task["source_location"])

        except (ValueError, KeyError, TypeError) as error:
            self.get_logger().error(f"Task rejected: {error}")
            self.publish_status("TASK_REJECTED")

    def validate_task(self, task):
        if task.get("action") != "fetch_and_deliver":
            raise ValueError("Unsupported action")

        if task.get("object") not in ALLOWED_OBJECTS:
            raise ValueError("Unsupported object")

        if task.get("source_location") not in ALLOWED_LOCATIONS:
            raise ValueError("Unsupported source location")

        if task.get("destination") != "user":
            raise ValueError("Unsupported destination")

        return True
    
    def load_locations(self, path):
        with open(path) as f:
            data = yaml.safe_load(f)
        locations = data["locations"]
        self.get_logger().info(
            f"Loaded {len(locations)} locations from {path}: "
            f"{sorted(locations)}"
        )
        return locations
    
    def make_pose(self, location):
        pose = PoseStamped()
        pose.header.frame_id = "map"
        pose.header.stamp = self.get_clock().now().to_msg()
        pose.pose.position.x = float(location["x"])
        pose.pose.position.y = float(location["y"])
        yaw = float(location.get("yaw", 0.0))
        pose.pose.orientation.z = math.sin(yaw / 2.0)
        pose.pose.orientation.w = math.cos(yaw / 2.0)
        return pose

    def navigate(self, location_name):
        if not self.nav_client.wait_for_server(timeout_sec=2.0):
            self.get_logger().error("Nav2 action server not available")
            self.publish_status("NAVIGATION_FAILED")
            return

        goal = NavigateToPose.Goal()
        goal.pose = self.make_pose(self.locations[location_name])

        self.publish_status(f"NAVIGATING_TO_{location_name.upper()}")
        future = self.nav_client.send_goal_async(goal)
        future.add_done_callback(self.goal_response_callback)

    def goal_response_callback(self, future):
        handle = future.result()
        if not handle.accepted:
            self.get_logger().error("Navigation goal rejected")
            self.publish_status("NAVIGATION_FAILED")
            return
        handle.get_result_async().add_done_callback(self.result_callback)

    def result_callback(self, future):
        status = future.result().status
        if status == 4:  # GoalStatus.STATUS_SUCCEEDED
            self.publish_status("ARRIVED_AT_SOURCE")
        else:
            self.get_logger().error(f"Navigation ended with status {status}")
            self.publish_status("NAVIGATION_FAILED")


def main(args=None):
    rclpy.init(args=args)

    node = TaskCoordinatorNode()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()