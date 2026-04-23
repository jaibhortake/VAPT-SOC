import pexpect
import sys

def test_tele():
    child = pexpect.spawn('./dronextract', encoding='utf-8', cwd='/home/anuj/Desktop/Wifi_scanner/backend/DroneXtract')
    
    child.expect(r'INPUT')
    child.sendline('2')
    
    child.expect(r'INPUT')
    child.sendline('2')
    
    child.expect(r'FILE PATH')
    child.sendline('test-data/FlightRecord.csv')
    
    idx = child.expect([r'Select Value to Visualize', pexpect.EOF, pexpect.TIMEOUT], timeout=30)
    
    child.sendline('2')
    
    idx = child.expect([r'ENTER INPUT', pexpect.EOF, pexpect.TIMEOUT], timeout=30)
    output = child.before
    print("OUTPUT OF GRAPH:")
    with open('debug_output.txt', 'w') as f:
        f.write(output)
    print("Written to debug_output.txt")

test_tele()
