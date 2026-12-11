## Requirements

### Installation
You will need pigpio to use the IR LED to shoot the targets.
```
sudo apt update
sudo apt upgrade
sudo apt install unzip
wget https://github.com/joan2937/pigpio/archive/master.zip
unzip master.zip
cd pigpio-master
make
sudo make install
```

### Electrical diagram
The IR LED needs to be connected to GPIO 17 through a 150Ω resistor as shown on the diagram :
![](ir_rpi_cannon.png)

## API use

`example.py` is a simple file to showcase how to shoot the IR LED, `lib_ir.py` needs to be located on the same folder.

> [!IMPORTANT]
> It is mandatory to use the shoot function for the challenges.