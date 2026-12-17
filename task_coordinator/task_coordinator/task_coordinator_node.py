import json

import rclpy
from rclpy.node import Node
from std_msgs.msg import String

import os
import yaml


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