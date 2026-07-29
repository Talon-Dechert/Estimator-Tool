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
partitionLine = "*" * 40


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
    #single out the name of the lis file and job name for new txt file
    pathList = selected.split('/')
    fileNameSplit = pathList[-1].split('.')
    fileNameDT = fileNameSplit[0]
    fileNameJobNumBig = pathList[-4].split(' ')
    fileNameJobNum = fileNameJobNumBig[0]
    fileNameFull = f"{fileNameJobNum} {fileNameDT}.txt"

    #write all info to a new file
    with open(fileNameFull, "w") as file:
        file.write(f"User selected: {selected} \n")
        assemblyInfo, partInfoList = collectInfo(selected)
        file.write(assemblyInfo)

        for p in partInfoList:
            file.write(f"{p.name} \n CNC travel: {p.cncTravel} \n Saw cycles: {p.sawCycles} \n Bend cycles: {p.bendCycles} \n\n{partitionLine}\n\n")
        
    return fileNameFull



# Organize all the info to be presented in txt file
def collectInfo(selected):
    valuesList = lisParser(selected)
    cnc = valuesList[0]
    saw = valuesList[1]
    bend = valuesList[2]
    partInfo = valuesList[3]
    glueValue = valuesList[4]
    
    createdOn = upToDate(selected)

    for v in partInfo:
        if v.cncTravel < 1:
            v.cncTravel = f"Missing CNC info for {v.name}"
        if v.sawCycles < 1:
            #print(f"Saw cycle value: {v.sawCycles}")
            v.sawCycles = f"Missing saw info for {v.name}"
            #print(f"Saw cycle value updated to: {v.sawCycles}")
        if v.bendCycles < 1:
            #print(f"Bend cycle value: {v.bendCycles}")
            v.bendCycles = f"Missing bend info for {v.name}"
            #print(f"Bend cycle value updated to: {v.bendCycles}")

    infoCombined = f"\n******** The lis file was updated on {createdOn} ******** \n******** Please make sure this is up to date for your quote. ******** \n\nGluing time: \n\n{glueValue} hours \n\n\nCNC: \n\n{cnc} \n\nSaw: \n\n{saw} \n\nBend: \n\n{bend} \n\n{partitionLine}\n\n"
    return infoCombined, partInfo



# Error check for unintended path issues    
def errChk(selected):
    # Double check the filepath works
    path = Path(selected)
    if not path.is_file():
        error = f"Error: The file '{file_path}' does not exist."
        return error
    else:
        return None


# Cleans up time values to present them in Hours, Minutes, and Seconds together
def cleanTime(seconds):
    appMins = 0.0
    appHours = 0.0
    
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


# Displays time only in hours for sales input data
def fractHours(seconds):
    appMins = 0.0
    appHours = 0.0

    appMins = seconds/60
    appHours = appMins/60

    appHoursTrunc = math.trunc(appHours * 100)/100
    return(appHoursTrunc)


# Displays gluing time given in minutes as a fraction of hours for sales data
def glueHours(glueValue):
    appHours = glueValue/60

    appHoursTrunc = math.trunc(appHours * 100)/100
    return appHoursTrunc


# Parses the lis file and returns values for CNC, Saw, and Bend
def lisParser(selected):
    lineCount = 0
    partNum = 0
    meters = 0.0
    length = 'Longueur des trajets'

    # Gluing time for assembly
    glueLine = 'Temps global de collage'

    # CNC variables
    cncSeconds = 0.0
    partSumCNC = 0.0
    totalSumCNC = 0.0
    inCNCZone = False
    cncOp = 'CW_OP_DRILL'

    # Saw variables
    sawSeconds = 0.0
    partSumSaw = 0.0
    totalSumSaw = 0.0
    inSawZone = False
    sawVCL = 'MEC_VCL'
    sawVCG = 'MEC_VCG'
    sawPasses = 'Type usinage'

    # Bend variables
    bendSeconds = 0.0
    partSumBend = 0.0
    totalSumBend = 0.0
    inBendZone = False
    bendVCL = 'PLI_VCL'
    bendVCG = 'PLI_VCG'
    bendCycle = 'Type'
    
    endZone = 'FIN_PHASE'
    identifyName = 'Nom piece'
    identifyEndPart = 'FIN_PIECE'
    endPart = False
    partList = []
    
    class PartInfo:
        def __init__(self, name, cncTravel, sawCycles, bendCycles):
            self.name = name
            self.cncTravel = cncTravel
            self.sawCycles = sawCycles
            self.bendCycles = bendCycles


    with open(selected, 'r') as cf:
        lines = cf.readlines()
        for row in lines:
            lineCount += 1

            # Get gluing time
            if row.find(glueLine) != -1:
                rowSplit = row.split(':')
                justValue = rowSplit[-1].split('\n')
                glueValue = float(justValue[0])
                continue

            # Determine if part ended
            if row.find(identifyEndPart) != -1:
                endPart = True
                #continue
                
            if endPart:
                partNum +=1
                newPart = PartInfo(partName, partSumCNC, partSumSaw, partSumBend)
                partList.append(newPart)
                print(f"End part: {partName} \nCNC: {partSumCNC} \nSaw: {partSumSaw} \nBend: {partSumBend} \n")
                totalSumCNC += partSumCNC
                print(f"CNC Total Sum: {totalSumCNC} \n")
                totalSumSaw += partSumSaw
                print(f"Saw sum: {totalSumSaw}")
                totalSumBend += partSumBend
                print(f"Bend sum: {totalSumBend}")
                endPart = False
                partSumCNC = 0.0
                partSumSaw = 0.0
                partSumBend = 0.0
                continue


            # Determine current part name
            if row.find(identifyName) != -1:
                rowSplit = row.split(':')
                justName = rowSplit[-1].split('\n')
                partName = justName[0]
                print(f"Checking part {partName} \n")
                continue

            # Determine if CNC operation
            if row.find(cncOp) != -1:
                inCNCZone = True
                continue

            # Determine if Saw operation
            if row.find(sawVCL) != -1 or row.find(sawVCG) != -1:
                inSawZone = True
                continue

            # Determine if Bend Operation
            if row.find(bendVCL) != -1 or row.find(bendVCG) != -1:
                inBendZone = True
                continue

            elif row.find(endZone) != -1:
                inCNCZone = False
                inSawZone = False
                inBendZone = False
                continue

            # Sum up tool path trajectory
            if inCNCZone and row.find(length) != -1:
                values = row.split(':')
                toolPathLengthValue = values[-1].split(' ')
                print(f"Part CNC toolpath length: {toolPathLengthValue[0]}")
                partSumCNC += float(toolPathLengthValue[0])
                print(f"Part sum total: {partSumCNC} \n")
                continue
            

            # Sum up number of Saw passes
            if inSawZone and row.find(sawPasses) != -1:

                values = row.split(':')
                justNumber = values[-1].split("\n")

                # Check if the value in the string is a number
                if not justNumber[0].isdigit():
                    print(f'Cannot find saw value in following row \nPart {partName} \n"{row}"\n Line {lineCount}\n\n')
                    continue
                else:
                    partSumSaw += float(justNumber[0])
                    if partSumSaw < 1:
                        print(f"Missing Saw info for part {partName}")
                    continue

            # Sum up number of Bend cycles
            if inBendZone and row.find(bendCycle) != -1:

                values = row.split(':')
                justNumber = values[-1].split("\n")

                # Check if the value in the str is a number
                if not justNumber[0].isdigit():
                    print('Cannot find bend value in following row \nPart {partName} \n"{row}"\n Line {lineCount}\n\n')
                    continue
                else:
                    partSumBend += float(justNumber[0])
                    print(f"Bends: {partSumBend}")
                    if partSumBend < 1:
                        print(f"Missing bend info for part {partName}")
                        continue
    
    
    return [cncMachineTime(totalSumCNC), sawTime(totalSumSaw), bendTime(totalSumBend), partList, glueHours(glueValue)]

def cncMachineTime(totalSumCNC):

    #Rounds to whole mm
    totalSumRounded = math.trunc(totalSumCNC)
    
    meters = totalSumRounded/1000

    # This is the value to change if average tool speed ever changes. This value is in seconds.
    toolSpeedPerMeter = 25
    
    #Determines approximate time of tool travel per meter in seconds
    cncSeconds = meters * toolSpeedPerMeter
    
    cncTime = fractHours(cncSeconds)

    message = f"Total toolpath travel distance: {totalSumRounded}mm or {meters}m \n\nBased on expected tool travel time of {toolSpeedPerMeter} seconds per meter. \n\nApproximate time on CNC Machines: \n{cncTime} Hours per unit. \n"

    #cncTimeList = cleanTime(cncSeconds)
    #message = f"Total toolpath travel distance: {totalSumRounded}mm or {meters}m \n\nApproximate time on CNC Machines: \n{cncTimeList[0]} Hours, {cncTimeList[1]} Minutes, {cncTimeList[2]} Seconds per unit \n\nBased on expected tool travel time of {toolSpeedPerMeter} seconds per meter. \n"
        
    return message



def sawTime(totalSumSaw):
    
    warningSaw = f'Not enough information programmed for Saw quote estimation. \nMake sure the Saw processes are given a number in SolidworksCAM in the "Text" field. \nRefer to engineering to fix.\n'

    if totalSumSaw < 1:
        print("Returning saw warning")
        return warningSaw
        
    # This is the value set for the amount of time per saw operation. It is in seconds.
    sawCycle = 10

    # This is the amount of seconds for one unit
    sawSeconds = totalSumSaw * sawCycle
 
    sawTime = fractHours(sawSeconds)

    message = f"Total number of Saw passes: {totalSumSaw} \n\nExpected time per pass {sawCycle} seconds. \n\nTotal Saw time: \n{sawTime} Hours per unit.\n"

    #sawTimeList = cleanTime(sawSeconds)
    #message = f"Total number of Saw passes: {totalSum} \n\nExpected time per pass {sawCycle} seconds. \n\nTotal Saw time: \n{sawTimeList[0]} Hours, {sawTimeList[1]} Minutes, {sawTimeList[2]} Seconds per unit.\n"


    
    return message




def bendTime(totalSumBend):

    warning = 'Not enough information programmed for Bend quote estimation. \nMake sure the Bend processes are given a number in SolidworksCAM in the "Text" field. \nRefer to engineering to fix.\n'

    if totalSumBend < 1:
        print("Returning bend warning")
        return warning

    # This is the value set for the amount of time per bend cycle. It is in seconds.
    bendCycle = 40

    # This is the amount of seconds for one unit
    bendSeconds = totalSumBend * bendCycle

    bendTime = fractHours(bendSeconds)

    message = f"Total number of Bending Cycles: {totalSumBend} \n\nExpected time per cycle {bendCycle} seconds. \n\nTotal Bend time: \n{bendTime} Hours per unit.\n"

    #bendTimeList = cleanTime(bendSeconds)
    #message = f"Total number of Bending Cycles: {totalSum} \n\nExpected time per cycle {bendCycle} seconds. \n\nTotal Bend time: \n{bendTimeList[0]} Hours, {bendTimeList[1]} Minutes, {bendTimeList[2]} Seconds per unit.\n"


    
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
