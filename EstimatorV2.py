from ctypes import windll
import os, math
from tkinter import filedialog, Tk
from pathlib import Path
from datetime import datetime




def Mbox (title, text, style):
    return windll.user32.MessageBoxW(0, text, title, 0x1000)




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





def cncMachineTime(selected):
    totalSum = 0.0
    meters = 0.0
    appSeconds = 0.0
    appMins = 0.0
    appHours = 0.0
    ##error = 1

    try:
        with open(selected, 'r') as cf:
            lines = cf.readlines()
            for row in lines:
                # CNC trajectory values summed up
                #cncOp = 'CW_OP_DRILL'
                length = 'Longueur des trajets'
                #if row.find(cncOp) != -1
                if row.find(length) != -1:
                    values = row.split(':')
                    justNumber = values[-1].split(' ')
                    ##print(justNumber)
                    totalSum += float(justNumber[0])

        #Rounds to the nearest mm
        totalSumRounded = math.trunc(totalSum)
        
        #Determines meters
        meters = totalSumRounded/1000

        #Determines approximate time of tool travel per meter in seconds, minutes, and hours
        appSeconds = meters * 25
        appMins = appSeconds/60
        appHours = appMins/60
        
        #Cleans up time values to present them in Hours, Minutes, and Seconds together
        presentableSeconds = math.trunc(appSeconds)
        presentableMins = math.trunc(appMins)
        presentableHours = math.trunc(appHours)
        while presentableSeconds > 60:
            presentableSeconds -= 60
        while presentableMins > 60:
            presentableMins -= 60
        
        
        print(f"---Parsing Complete---")
        #print(f"Total toolpath travel distance: {totalSumRounded}mm OR {meters} meters per unit")
        
        message = f"Total toolpath travel distance: {totalSumRounded}mm or {meters}m \n\nApproximate time on CNC Machines: \n{presentableHours} Hours, {presentableMins} Minutes, {presentableSeconds} Seconds per unit \n"
        
        return message

    except Exception as e:
        print(f"An error occurred while reading the file: {e}")
        error = f"An error occurred while reading the file: {e}"
        return error



def upToDate(selected):
    #Get raw creation time
    creation = os.path.getctime(selected)

    #Convert to readable datetime object
    creationObj = datetime.fromtimestamp(creation)

    #Format for readability
    formattedCreation = creationObj.strftime("%Y-%m-%d %H:%M:%S")
    creationList = formattedCreation.split(' ')
    relevantCreation = creationList[0]
    #print(f"Lis file was updated on {relevantCreation} \nPlease make sure this is up to date for your quote.")
    
    return relevantCreation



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




def sawTime(selected):
    totalSum = 0.0
    meters = 0.0
    appSeconds = 0.0
    appMins = 0.0
    appHours = 0.0

    #try:
        #with open(selected, 'r') as cf:
            #lines = cf.readlines()
            #for row in lines:
                #sawOpVCL = 'MEC_VCL'
                #sawOpVCG = 'MEC_VCG'
    return




def bendTime(selected):
    return


def collectInfo(selected):
    cnc = cncMachineTime(selected)
    saw = sawTime(selected)
    bend = bendTime(selected)
    createdOn = upToDate(selected)

    infoCombined = f"******** The lis file was updated on {createdOn} ******** \n******** Please make sure this is up to date for your quote. ******** \n\nCNC: \n\n{cnc} \n\nSaw: \n\n{saw} \n\nBend: \n\n{bend}"
    return infoCombined

    
def errChk(selected):
    # Double check the filepath works
    path = Path(selected)
    if not path.is_file():
        error = f"Error: The file '{file_path}' does not exist."
        return error
    else:
        return None


chosen_file = get_file_path_gui()

if chosen_file:
    if errChk(chosen_file) is None:
        #print(f"User selected: {chosen_file}")
        Mbox('Creation date', f"The lis file was updated on {upToDate(chosen_file)} \nPlease make sure no mods have been made since.", 0)
        #Mbox('CNC:', cncMachineTime(chosen_file), 0)
        Mbox('New File', f"Quote estimate information has been written to a new file named: \n{fileWrite(chosen_file)}", 0)
    else:
        MBox('Error', error, 0)
else:
    print("User cancelled the selection.")
