#!/bin/bash

pod=$(oc get pods --no-headers | awk '{print $1}')
echo $pod

while true 
do
  oc exec -it $pod -n enctest -- cat /sys/fs/cgroup/cpu.stat
  sleep 5
done
