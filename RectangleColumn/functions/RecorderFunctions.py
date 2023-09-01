import os
import openseespy.opensees as op



def getPushoverRecorders(SpecimenName, ExpName, n):
    
    baseName = os.path.join('outputs', SpecimenName, ExpName)
    if not os.path.exists(baseName):
        os.makedirs(baseName)
    
    
    # recorder('Node', '-file', filename, '-xml', filename, '-binary', filename, '-tcp', inetAddress, port, '-precision', nSD=6, 
    #           '-timeSeries', tsTag, '-time', '-dT', deltaT=0.0, '-closeOnWrite', '-node', *nodeTags=[], '-nodeRange', startNode, endNode, 
    #           '-region', regionTag, '-dof', *dofs=[], respType)
    op.recorder('Node', '-file', os.path.join(baseName, 'Top_Dsp.out'), '-time', '-nodeRange', n, n, '-dof', 1,2,3, 'disp')
    op.recorder('Node', '-file', os.path.join(baseName, 'Reactions.out'), '-time', '-nodeRange', 1, 1, '-dof', 1,2,3, 'reaction')
    
    