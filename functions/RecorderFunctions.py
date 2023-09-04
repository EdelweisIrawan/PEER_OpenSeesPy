import os
import openseespy.opensees as op



def getPushoverRecorders(args, config):
    # recorder('Node', '-file', filename, '-xml', filename, '-binary', filename, '-tcp', inetAddress, port, '-precision', nSD=6, 
    #           '-timeSeries', tsTag, '-time', '-dT', deltaT=0.0, '-closeOnWrite', '-node', *nodeTags=[], '-nodeRange', startNode, endNode, 
    #           '-region', regionTag, '-dof', *dofs=[], respType)
    op.recorder('Node', '-file', os.path.join(args.result_dir, 'out', 'Top_Dsp.out'), '-time', '-nodeRange', config.n_nodes, config.n_nodes, '-dof', 1,2,3, 'disp')
    op.recorder('Node', '-file', os.path.join(args.result_dir, 'out', 'Reactions.out'), '-time', '-nodeRange', 1, 1, '-dof', 1,2,3, 'reaction')
    
    