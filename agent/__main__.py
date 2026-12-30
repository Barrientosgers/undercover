"""Run the agent: every waiting claim, or the one named."""

import sys

from agent.main import work, work_queue

if len(sys.argv) > 1:
    print(work(sys.argv[1]))
else:
    work_queue()
