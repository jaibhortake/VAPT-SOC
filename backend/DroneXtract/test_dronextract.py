import pexpect
import sys

def test_tele():
    child = pexpect.spawn('./dronextract', encoding='utf-8', cwd='/home/anuj/Desktop/Wifi_scanner/backend/DroneXtract')
    
    child.expect(r'INPUT')
    child.sendline('2')
    
    child.expect(r'INPUT')
    child.sendline('2')
    
    child.expect(r'FILE PATH')
    # Using a test file, let's see if one exists
    child.sendline('test-data/FlightRecord.csv')
    
    child.expect(r'Select Value to Visualize')
    # Let's see the menu
    print("MENU:\n", child.before)
    
    # Send parameter 2
    child.sendline('2')
    
    child.expect(r'ENTER INPUT')
    print("\nOUTPUT FOR 2:\n", child.before)

test_tele()
