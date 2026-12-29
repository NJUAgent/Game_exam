"""Line-delimited JSON for one isolated controller."""
import importlib.util
import json
import sys


def main():
    wire = sys.stdout
    sys.stdout = sys.stderr
    print('{"ready": true}', file=wire, flush=True)
    spec = importlib.util.spec_from_file_location("controller", "/submission/controller.py")
    controller = None
    for request in sys.stdin:
        # Both seats pay for initialization during their own first decision.
        if controller is None:
            controller = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(controller)
        action = controller.act(json.loads(request))
        if not isinstance(action, str) or len(action) > 16:
            action = None
        print(json.dumps(action), file=wire, flush=True)


if __name__ == "__main__":
    main()
