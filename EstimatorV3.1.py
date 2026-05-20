from ctypes import windll
import os, math, re
from tkinter import filedialog, Tk
from pathlib import Path
from datetime import datetime


# Set times for bending of different materials and thicknesses
# Eventually need to set more dynamic variables for these to be properly utilized
# These are just being saved here for future reference
#bendTime3mm = 30
#bendTime4mm = 40
#bendTime6mm = 50
#bendTimeAcrylic = 65
#bendTimePC = 70
#bendTableLength = 1016



# Message box for alerts
def Mbox (title, text, style):
    return windll.user32.MessageBoxW(0, text, title, 0x1000)



# File selection window
def get_file_path_gui():
    # Set up a temp root window and immediately hide it
    root = Tk()
    root.withdraw()

    #Bring file dialog to the front
    root.attributes("-topmost", True)

    # Open prompt selector
    print("Opening file selector window...")
    file_path = filedialog.askopenfilename(
        title="Select a lis file",
        filetypes=[
            ("lis Files", "*.lis"),
            ("All files", "*.*"),
            ],
        )

    return file_path



# Retrieve info on when the file was last updated
def upToDate(selected):
    #Get raw last modified date time
    creation = os.path.getmtime(selected)

    #Convert to readable datetime object
    creationObj = datetime.fromtimestamp(creation)

    #Format for readability
    formattedCreation = creationObj.strftime("%Y-%m-%d %H:%M:%S")
    creationList = formattedCreation.split(' ')
    relevantCreation = creationList[0]
    #print(f"Lis file was updated on {relevantCreation} \nPlease make sure this is up to date for your quote.")
    
    return relevantCreation


# Write txt file with information generated in this utility
def fileWrite(selected):
    #single out the name of the lis file for new txt file
    pathList = selected.split('/')
    fileNameSplit = pathList[-1].split('.')
    fileNameDT = fileNameSplit[0]
    fileNameJobNumBig = pathList[-4].split(' ')
    fileNameJobNum = fileNameJobNumBig[0]
    fileNameFull = f"{fileNameJobNum} {fileNameDT}.txt"

    #write all info to a new file
    with open(fileNameFull, "w") as file:
        file.write(f"User selected: {selected} \n")
        file.write(collectInfo(selected))
    return fileNameFull



# Organize all the info to be presented in txt file
def collectInfo(selected):
    cnc = cncMachineTime(selected)
    saw = sawTime(selected)
    bend = bendTime(selected)
    createdOn = upToDate(selected)

    infoCombined = f"******** The lis file was updated on {createdOn} ******** \n******** Please make sure this is up to date for your quote. ******** \n\nCNC: \n\n{cnc} \n\nSaw: \n\n{saw} \n\nBend: \n\n{bend}"
    return infoCombined



# Error check for unintended path issues    
def errChk(selected):
    # Double check the filepath works
    path = Path(selected)
    if not path.is_file():
        error = f"Error: The file '{file_path}' does not exist."
        return error
    else:
        return None


def lisParser(selected):

    return [totalSumCNC, totalSumSaw, totalSumBend]

def cncMachineTime(selected):
    totalSumCNC = 0.0
    meters = 0.0
    appSeconds = 0.0
    appMins = 0.0
    appHours = 0.0
    inCNCZone = False
    endZone = 'FIN_PHASE'
    cncOp = 'CW_OP_DRILL'
    toolPathLength = 'Longueur des trajets'
    identifyName = 'Nom piece'


    with open(selected, 'r') as cf:
        lines = cf.readlines()
        for row in lines:
            
            # Determine current part name
            if row.find(identifyName) != -1:
                rowSplit = row.split(':')
                partName = rowSplit[-1]
                continue

            # Determine if CNC operation
            if row.find(cncOp) != -1:
                inCNCZone = True
                continue
                
            elif row.find(endZone) != -1:
                inCNCZone = False
                continue

            # Sum up tool path trajectory
            if inCNCZone and row.find(toolPathLength) != -1:
                    values = row.split(':')
                    toolPathLengthValue = values[-1].split(' ')
                    print(f"CNC toolpath length: {toolPathLengthValue[0]}")
                    totalSumCNC += float(toolPathLengthValue[0])
                    print(f"CNC Sum: {totalSumCNC}")

    #Rounds to whole mm
    totalSumRounded = math.trunc(totalSumCNC)
    
    meters = totalSumRounded/1000

    # This is the value to change if average tool speed ever changes. This value is in seconds.
    toolSpeedPerMeter = 25
    

    #Determines approximate time of tool travel per meter in seconds, minutes, and hours
    appSeconds = meters * toolSpeedPerMeter
    appMins = appSeconds/60
    appHours = appMins/60
    appHoursTrunc = math.trunc(appHours * 100)/100
        
    #Cleans up time values to present them in Hours, Minutes, and Seconds together
    presentableSeconds = math.trunc(appSeconds)
    presentableMins = math.trunc(appMins)
    presentableHours = math.trunc(appHours)
    while presentableSeconds > 60:
        presentableSeconds -= 60
    while presentableMins > 60:
        presentableMins -= 60
        
        
    print(f"---CNC Parsing Complete---")

    message = f"Total toolpath travel distance: {totalSumRounded}mm or {meters}m \n\nApproximate time on CNC Machines: {appHoursTrunc} Hours per unit. \n\nBased on expected tool travel time of {toolSpeedPerMeter} seconds per meter. \n"
    #message = f"Total toolpath travel distance: {totalSumRounded}mm or {meters}m \n\nApproximate time on CNC Machines: \n{presentableHours} Hours, {presentableMins} Minutes, {presentableSeconds} Seconds per unit \n\nBased on expected tool travel time of {toolSpeedPerMeter} seconds per meter. \n"
        
    return message


def cleanTime(seconds):
    appMins = seconds/60
    appHours = appMins/60

    presentableSeconds = math.trunc(seconds)
    presentableMins = math.trunc(appMins)
    presentableHours = math.trunc(appHours)

    while presentableSeconds > 59:
        presentableSeconds -= 60
    while presentableMins > 59:
        presentableMins -= 60
        
    return [presentableHours, presentableMins, presentableSeconds]



def sawTime(selected):
    totalSum = 0.0
    meters = 0.0
    appSeconds = 0.0
    appMins = 0.0
    appHours = 0.0
    inSawZone = False
    endZone = 'FIN_PHASE'
    warning = f'Not enough information programmed for Saw quote estimation. \nMake sure the Saw processes are given a number in SolidworksCAM in the "Text" field. \nRefer to engineering to fix.\n'
    sawVCL = 'MEC_VCL'
    sawVCG = 'MEC_VCG'
    length = 'Longueur des trajets'
    passes = 'Type usinage'


    with open(selected, 'r') as cf:
        lines = cf.readlines()
        for row in lines:


            # Determine current part name
            identifyName = 'Nom piece'
            if row.find(identifyName) != -1:
                rowSplit = row.split(':')
                partName = rowSplit[-1]
                continue
            
            # Determine if in Saw operation
            if row.find(sawVCL) != -1 or row.find(sawVCG) != -1:
                inSawZone = True
                continue
                
            elif row.find(endZone) != -1:
                inSawZone = False
                continue

            # Sum up number of passes
            if inSawZone and row.find(passes) != -1:

                values = row.split(':')
                justNumber = values[-1].split("\n")

                # Check if the value in the string is a number
                if not justNumber[0].isdigit():
                    print("Returning saw warning")
                    return warning
                else:
                    toSum = float(justNumber[0])
                    print(f"Saw: {toSum}")
                    totalSum += toSum
                    print(f"Saw sum: {totalSum}")
                    if totalSum < 1:
                        print(f"No Saw info found for part {partName}")
                        continue
                        

    if totalSum < 1:
        print("Returning saw warning")
        return warning
        
    # This is the value set for the amount of time per saw operation. It is in seconds.
    sawCycle = 10

    # This is the amount of seconds for one unit
    appSeconds = totalSum * sawCycle
    appMins = appSeconds/60
    appHours = appMins/60
    appHoursTrunc = math.trunc(appHours * 100)/100

    #Cleans up time values to present them in Hours, Minutes, and Seconds together
    presentableSeconds = math.trunc(appSeconds)
    presentableMins = math.trunc(appMins)
    presentableHours = math.trunc(appHours)
    while presentableSeconds > 60:
        presentableSeconds -= 60
    while presentableMins > 60:
        presentableMins -= 60


    message = f"Total number of Saw passes: {totalSum} \n\nExpected time per pass {sawCycle} seconds. \n\nTotal Saw time: \n{appHoursTrunc} Hours per unit.\n"
    #message = f"Total number of Saw passes: {totalSum} \n\nExpected time per pass {sawCycle} seconds. \n\nTotal Saw time: \n{presentableHours} Hours, {presentableMins} Minutes, {presentableSeconds} Seconds per unit.\n"


    
    return message




def bendTime(selected):
    totalSum = 0.0
    meters = 0.0
    appSeconds = 0.0
    appMins = 0.0
    appHours = 0.0
    inZone = False
    endZone = 'FIN_PHASE'
    warning = 'Not enough information programmed for Bend quote estimation. \nMake sure the Bend processes are given a number in SolidworksCAM in the "Text" field. \nRefer to engineering to fix.\n'
    bendVCL = 'PLI_VCL'
    bendVCG = 'PLI_VCG'
    length = 'Longueur des trajets'
    passes = 'Type'


    with open(selected, 'r') as cf:
        lines = cf.readlines()
        for row in lines:

            # Determine current part name
            identifyName = 'Nom piece'
            if row.find(identifyName) != -1:
                rowSplit = row.split(':')
                partName = rowSplit[-1]
                continue
            
            # Determine if in Bend operation
            if row.find(bendVCL) != -1 or row.find(bendVCG) != -1:
                inZone = True
                continue
                
            elif row.find(endZone) != -1:
                inZone = False
                continue

            # Sum up number of passes
            if inZone and row.find(passes) != -1:
                
                values = row.split(':')
                justNumber = values[-1].split('\n')

                # Check if the value in the str is a number
                if not justNumber[0].isdigit():
                    print("Returning bend warning")
                    return warning
                else:
                    toSum = float(justNumber[0])
                    print(f"Bends: {toSum}")
                    totalSum += toSum
                    print(f"Bend sum: {totalSum}")
                    if totalSum < 1:
                        print(f"No bend info found for part {partName}")
                        continue

    if totalSum < 1:
        print("Returning bend warning")
        return warning

    # This is the value set for the amount of time per bend cycle
    bendCycle = 40

    # This is the amount of seconds for one unit
    appSeconds = totalSum * bendCycle
    appMins = appSeconds/60
    appHours = appMins/60
    appHoursTrunc = math.trunc(appHours * 100)/100

    #Cleans up time values to present them in Hours, Minutes, and Seconds together
    presentableSeconds = math.trunc(appSeconds)
    presentableMins = math.trunc(appMins)
    presentableHours = math.trunc(appHours)
    while presentableSeconds > 60:
        presentableSeconds -= 60
    while presentableMins > 60:
        presentableMins -= 60


    message = f"Total number of Bending Cycles: {totalSum} \n\nExpected time per cycle {bendCycle} seconds. \n\nTotal Bend time: \n{appHoursTrunc} Hours per unit.\n"
    #message = f"Total number of Bending Cycles: {totalSum} \n\nExpected time per cycle {bendCycle} seconds. \n\nTotal Bend time: \n{presentableHours} Hours, {presentableMins} Minutes, {presentableSeconds} Seconds per unit.\n"


    
    return message


# Variable that calls the file path selector window
chosen_file = get_file_path_gui()


# After filepath is selected, this runs the rest of the program
if chosen_file:
    if errChk(chosen_file) is None:
        # Set an alert to point out the age of the chosen file
        Mbox('Creation date', f"The lis file was updated on {upToDate(chosen_file)} \nPlease make sure no mods have been made since.", 0)
        # Alert to inform the user of the new txt file
        Mbox('New File', f"Quote estimate information has been written to a new file named: \n{fileWrite(chosen_file)}", 0)
    else:
        MBox('Error', errChk(chosen_file), 0)
else:
    print("User cancelled the selection.")
