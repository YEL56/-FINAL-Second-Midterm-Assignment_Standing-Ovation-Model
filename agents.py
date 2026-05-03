###FINAL AGENTS##
###FINAL AGENTS##
###FINAL AGENTS##

from mesa.discrete_space import CellAgent

class AudienceAgent(CellAgent):                # blueprint of agent to be created in MODEL section 

    def __init__(                              #initialization traits lock in 
        self, model, cell, row, col, q
    ):            
        super().__init__(model)       
        self.cell = cell
        self.model = model
        self.row = row
        self.col = col                         #column 
        self.q = q                             #agent's own assessment of quality of the performance
        self.state = 0                         #every agent is sitting (0) initially 
        self.next_state = 0                    #every agent is sitting (0) by default in next_state


#Step 0: agents make sit/stand decision based on own judgment 
    def step_zero(self):                       
        self.state = 0 if self.q < self.model.threshold else 1   # if the agent's quality assessment is lower than agent's threshold (globally given in the MODEL section) to stand, it sits. 
                                                                ## i assumed if threshold is met exactly, agent stands
        self.next_state = self.state                             # copy the Step 0 sit/stand result into next_state (Step 1)              
       

#Step 1 onward:  use majority rule (50:50 random for tie breaker) to make sit/stand decision
    
    def get_visible_neighbors(self):                                # each agent gets a visible neighbor by...
        return self.model.get_visible_neighbors(self.row, self.col) # passing on own coordinates to the MODEL and requesting that the MODEL can find the agent's visible neighbors 
                                                                   

    # Use majority rule (50:50 random for tie breaker)
    def majority_rule(self):                               

        visible_neighbors = self.get_visible_neighbors()    
        if not visible_neighbors:
            return self.state 
            
        standing = sum(n.state for n in visible_neighbors)  #an agent standing = total number of neighboring agents with a certain state 
        sitting = len(visible_neighbors) - standing         #an agent sitting = total number of all the agent's visible neighbors - total number of agents with "standing" state
        if standing > sitting:                              #More people are standing → I stand → return 1
            return 1
        elif standing < sitting:                            #More people are sitting -> I sit -> return 0
            return 0
        else: 
            return self.random.choice([0,1])                #"In the case of a tie, we assume that she sits or stands with equal probability"
                                                            
                                                    
    def commit_next_state(self):                            # for synchronized time schedule, 
        self.state = self.next_state                        # update "stored" state into new state 

