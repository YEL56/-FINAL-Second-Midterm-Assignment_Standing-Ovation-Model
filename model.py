###FINAL MODEL###
###FINAL MODEL###
###FINAL MODEL###

from mesa.discrete_space import CellAgent, OrthogonalMooreGrid
from mesa import Model
from mesa.datacollection import DataCollector
from agents import AudienceAgent

class OvationModel(Model):
    def __init__(
        self,
        width=20,                             # size of grid as stated in article (400 people)
        height=20,                            
        threshold=0.5,                        # threshold as stated in article (0.5)
        vision_type="five",                   # vision type = five by default 
        timing_type="sync",                   # timing type = synchronized by default
        rng=42,
    ):

        super().__init__(rng=rng)             # model params  - rng comes from MESA 

        self.width = width                    # model params  - rest comes from model itself
        self.height = height
        self.threshold = threshold
        self.vision_type = vision_type
        self.timing_type = timing_type

        self.grid = OrthogonalMooreGrid(      
            (self.width, self.height),
            torus=False,
            capacity=1,
            random=self.random,              
        )

        self.cells = {cell.coordinate: cell for cell in self.grid.all_cells}  # For every seat found, it grabs its location (like "Row A, Seat 5") and pairs it with the actual seat object itself.
        self.rounds_counter = 0                 
        self.changes_previous_step = 0           # Before the model runs (birth state), the number of changes from the previous step is 0. 
        self.running = True
        self.SM = None  # REVISED                #Stick in the Muds (SM) it not computed yet
        self.IE = None  # REVISED                #Information Efficiency (IE) is not computed yet

        self.create_agents()      
        self.step_zero() 
        initial_standing = sum(agent.state for agent in self.agents)     #total number initial standing agents after step 0
        self.initial_majority = 1 if initial_standing >= len(self.agents) / 2 else 0  # if majority is standing, return 1. If majority is sitting, return 0 

#Set up datacollector for all steps (step 0, 1, 2.....)
        self.datacollector = DataCollector( 
            model_reporters={
                "Standing": lambda model: sum(agent.state for agent in model.agents),
                "Sitting": lambda model: len(model.agents) - sum(agent.state for agent in model.agents),
                "Changes": lambda model: model.changes_previous_step,
                "Round": lambda model: model.rounds_counter,   
                "SM": lambda model: getattr(model, "SM", None),   # REVISED
                "IE": lambda model: getattr(model, "IE", None),   # REVISED
            }
        )

#collect data on step 0 only 
        self.datacollector.collect(self)   

# prepare to run step 0: go through every seat → put one person there → give them a random q 
    def create_agents(self):                            
        for row in range(self.height):               
            for col in range(self.width):            
                cell = self.cells[(col, row)]        
                q = float(self.rng.random())         
                agent = AudienceAgent(               
                    model=self,                      
                    cell=cell,                       
                    row=row,                         
                    col=col,                         
                    q=q,                             
                )   
            
#actually run Step 0: 
    def step_zero(self):                                        
        for agent in self.agents:                    
            agent.step_zero()        

#Step 1 preparations:                               # When getting agents, ...
    def in_bounds(self, row, col):                 
        return 0 <= row < self.height and 0 <= col < self.width  

    def get_agent_at(self, row, col):              # they must be at a coordinate ...
        if not self.in_bounds(row, col):           # where they are within bounds 
            return None                            # or else return None

        cell = self.cells[(col, row)]              # the cells (seat) must also be filled with an agent
        if len(cell.agents) == 0:                  # if there is no agent in the seat
            return None                            # return None
 
        return next(iter(cell.agents))             # get/extract an actual agent 
        
#Step 1 get visible neighbors
    
    def get_visible_neighbors(self, row, col):     # get neighbors using agent's coordinates
        positions = []                             
 
        positions.append((row, col - 1))           #for both cone and five visions, agents see their immediate left   
                                                   #...and right neighbors
        positions.append((row, col + 1))

        if self.vision_type == "five":             # if vision type = five 
            ahead_row = row - 1                    # agent can only see row immediately in front
            for dc in (-1, 0, 1):                  # in which delta columns are left, center, right
                positions.append((ahead_row, col + dc))   #add these three neighbors to the positions list

        elif self.vision_type == "cone":           # if vision type = cone
            depth = 1                              # say the agent's field of depth is one row 
            while row - depth >= 0:                # as long as the forward row still exists, keep looking ahead 
                ahead_row = row - depth            
                for dc in range(-depth, depth + 1):   # fan out for each row  
                    positions.append((ahead_row, col + dc))  
                depth += 1                         # look one row further forward next time

        else:
            raise ValueError(f"Unknown vision_type: {self.vision_type}")

        visible_agents = []                        
        for r, c in positions:                     # for the positions (coordinates) where neighbor agents can be 
                                                   #...present
            agent = self.get_agent_at(r, c)        
            if agent is not None:                  # if there is an agent located in those positions 
                visible_agents.append(agent)       # add to visible_agents list 

        return visible_agents

# Time Schedule (and track changes so model knows when to stop (i.e., when there are no changes)) 
#Sync   
    def synchronous_step(self):       
        
        for agent in self.agents:
            agent.next_state = agent.majority_rule()   

        changes = 0  
        for agent in self.agents:
            if agent.state != agent.next_state:      
                changes += 1
            agent.commit_next_state()                #def commit_next_state(self): self.state = self.next_state
        return changes
        
#Async_random
    def async_random_step(self):
        changes = 0
        for agent in self.agents.shuffle():
            new_state = agent.majority_rule()          
            if new_state != agent.state:
                changes += 1
            agent.state = new_state
        return changes
        
#Async_incentive    
    def compute_mismatch(self, agent):
        visible_neighbors = self.get_visible_neighbors(agent.row, agent.col)  # get neighbors for ONE agent

        return sum(1 for n in visible_neighbors if n.state != agent.state)


    def async_incentive_step(self):
        randomized_agents = list(self.agents.shuffle()) 

        ordered_agents = sorted(
            randomized_agents,
            key=lambda agent: self.compute_mismatch(agent), 
            reverse=True,                   #Sort the biggest mismatch scores first. reverse means in descending order
        )

        changes = 0
        for agent in ordered_agents:
            new_state = agent.majority_rule()          
            if new_state != agent.state:
                changes += 1
            agent.state = new_state
        return changes 

#Choose which time schedule to run among the three 
    def step(self):
        if not self.running:                    # if the model already stopped before this step even began, 
            return                              # do nothing

        if self.timing_type == "sync":            
            changes = self.synchronous_step()
        elif self.timing_type == "async_random": 
            changes = self.async_random_step()
        elif self.timing_type == "async_incentive":
            changes = self.async_incentive_step()
        else:
            raise ValueError(f"Unknown timing_type: {self.timing_type}")    

        self.rounds_counter += 1                  # after each round, increase round counter by +1        
        self.changes_previous_step = changes      # store how many agents changed 
                                      

        if changes == 0:                                               #if no one changed
            final_standing = sum(agent.state for agent in self.agents) #count how many agents are standing at the end 
            final_majority = 1 if final_standing >= len(self.agents) / 2 else 0  # if majority is standing = 1, if majority is sitting = 0 
            self.IE = 1 if final_majority == self.initial_majority else 0  
            
            opposite = sum(                                             #count how many are going against the crowd
                1 for agent in self.agents if agent.state != final_majority   
            )
            self.SM = (opposite / len(self.agents)) * 100  # % of people doing the opposite of the majority in a steady state

            
            self.running = False                                        # stop running

        self.datacollector.collect(self)                                # save all values: rounds_counter, changes, final_standing, final_sitting, SM, IE







