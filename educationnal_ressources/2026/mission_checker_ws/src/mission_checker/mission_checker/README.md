# Launch code:
```bash
ros2 run mission_checker mission_checker --ros-args -p team_name:=Irys -p port:=/dev/ttyUSB0 -p baudrate:=115200 -p csv_path:=./mission_results.csv
```

## Check USB rights:
```bash
sudo usermod -aG dialout $USER
```

## Dependencies
```bash
sudo apt install python3-serial
```