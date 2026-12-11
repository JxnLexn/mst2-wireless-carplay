#!/usr/bin/env python3
"""Run the V7b-2a synthetic suite against the V7c-1 source after send-path correction."""

import test_bt7b2a

test_bt7b2a.SOURCE_FILE = "wcp_bt_v7c1.c"

if __name__ == "__main__":
    test_bt7b2a.main()
