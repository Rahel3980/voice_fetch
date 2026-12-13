
import re

import rclpy
from rclpy.node import Node
from std_msgs.msg import String

from task_interpreter.task_schema import FetchTask


class TaskInterpreterNode(Node):

    def __init__(self):
        super().__init__("task_interpreter")

        self.publisher = self.create_publisher(
            String,
            "/fetch/task",
            10
        )

        self.subscription = self.create_subscription(
            String,
            "/voice/transcript",
            self.interpret_command,
            10
        )

        self.get_logger().info(
            "Task Interpreter ready. Waiting for voice commands."
        )

    def interpret_command(self, message):

        command = message.data.lower().strip()

        self.get_logger().info(f"Received: {command}")

        try:
            task = self.parse_command(command)
            task.validate()

            output = String()
            output.data = task.to_json()

            self.publisher.publish(output)

            self.get_logger().info(
                f"Task published: {output.data}"
            )

        except ValueError as error:
            self.get_logger().warning(
                f"Could not interpret command: {error}"
            )

    def parse_command(self, command):

        pattern = (
            r"bring me the (\w+) from the ([a-z_ ]+)"
        )

        match = re.search(pattern, command)

        if not match:
            raise ValueError("Command format not recognized")

        object_name = match.group(1)
        location = match.group(2).strip().replace(" ", "_")

        return FetchTask(
            action="fetch_and_deliver",
            object=object_name,
            source_location=location,
            destination="user"
        )


def main(args=None):

    rclpy.init(args=args)

    node = TaskInterpreterNode()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
