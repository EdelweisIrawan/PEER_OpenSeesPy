import functions.PlotFunctions as pf

specimen_name = "C307"
length = int(specimen_name[1]) * 500. 

# Plot Analysis
u, F = pf.plotPushover(SpecimenName = specimen_name, length = length)