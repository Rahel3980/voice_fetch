import json
import queue

import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import sounddevice as sd
from vosk import Model, KaldiRecognizer

MODEL_PATH = "/home/rahel/models/vosk-model-small-en-us-0.15"


class SpeechCommands(Node):
    def __init__(self):
        super().__init__("speech_commands")
        self.pub = self.create_publisher(String, "/voice/transcript", 10)
        self.q = queue.Queue()

        device_info = sd.query_devices(None, "input")
        self.samplerate = int(device_info["default_samplerate"])
        phrases = ["[unk]"] + [f"bring me the {o} from the {r}" for o in ("cup", "bottle", "book") for r in ("kitchen", "living room", "bedroom")]
        self.rec = KaldiRecognizer(Model(MODEL_PATH), self.samplerate, json.dumps(phrases))

        self.stream = sd.RawInputStream(
            samplerate=self.samplerate, blocksize=8000, dtype="int16",
            channels=1, callback=self.audio_cb)
        self.stream.start()
        self.create_timer(0.05, self.process_audio)
        self.get_logger().info("Listening... say a command.")

    def audio_cb(self, indata, frames, time, status):
        self.q.put(bytes(indata))

    def process_audio(self):
        while not self.q.empty():
            data = self.q.get()
            if self.rec.AcceptWaveform(data):
                text = json.loads(self.rec.Result()).get("text", "")
                if text:
                    self.get_logger().info(f"Heard: {text}")
                    self.pub.publish(String(data=text))


def main():
    rclpy.init()
    node = SpeechCommands()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.stream.stop()
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
