#!/bin/bash
# Interfaces UE (dans le netns ue1) et slice identifiée par l'IP
sudo ip netns exec ue1 ip -br -4 a | grep uesim | while read IF STATE IP; do
  case $IP in
    10.45.*) S="eMBB  (SST1/embb)" ;;
    10.46.*) S="URLLC (SST2/urllc)" ;;
    *)       S="?" ;;
  esac
  printf "%-10s %-16s %s\n" $IF ${IP%/*} "$S"
done
