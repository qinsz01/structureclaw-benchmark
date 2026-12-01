"""Protected post-seal reference evaluation of any issued C/M choice."""
import json
import sys
from .design_v7 import design


def main():
    payload=json.load(sys.stdin)
    truth=design(payload['reference'],payload['choice'],evidence=True)
    json.dump(truth,sys.stdout,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    sys.stdout.write('\n')


if __name__=='__main__':main()
