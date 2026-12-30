#!/bin/bash
# phone-baseline.sh NAME: the 11-app baseline twice. umask 0: the container's user has to write into the result folders
umask 0; cd /home/logan/atl-bench/w/atl; export IMAGE=atl-test-patched
bad=0; for n in 1 2; do ./baseline.sh results/$1-$n > /root/atl-base-$n.log 2>&1 || bad=1; done
echo "finished, $([ $bad = 0 ] && echo passed || echo FAILED)" >> /root/atl-base-2.log
exit $bad
