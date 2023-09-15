import numpy as np

def dispProfile(dispPeakHist):
    incr = 0.1
    dispIncHist = np.array([])
    for i in range(dispPeakHist.shape[0]-1):
        if dispPeakHist[i+1] > dispPeakHist[i]:
            incrModified = incr
        else:
            incrModified = -incr
        
        IncrHist = np.arange(dispPeakHist[i], dispPeakHist[i+1], incrModified)
        dispIncHist = np.append(dispIncHist, IncrHist)
        
    return dispIncHist
