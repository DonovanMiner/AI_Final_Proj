"""
Modified from wwagent.py written by Greg Scott

Modified to only do random motions so that this can be the base
for building various kinds of agent that work with the wwsim.py 
wumpus world simulation -----  dml Fordham 2019

# FACING KEY:
#    0 = up
#    1 = right
#    2 = down
#    3 = left

# Actions
# 'move' 'grab' 'shoot' 'left' right'

"""

from random import randint

# This is the class that represents an agent
from matplotlib import pyplot as plt

tr,atr=[],[]
tl,atl=[],[]
atrsum=0
numUpdates=0
epsilon=0.9

class WWAgent:

    def __init__(self):
        self.max=4 # number of cells in one side of square world
        self.stopTheAgent=False # set to true to stop th agent at end of episode
        self.position = (0, 3) # top is (0,0)
        self.directions=['up','right','down','left']
        self.facing = 'right'
        self.arrow = 1
        self.percepts = (None, None, None, None, None)
        self.map = [[ self.percepts for i in range(self.max) ] for j in range(self.max)]
        
        self.visited = [[0 for i in range(self.max)] for j in range(self.max) ] #track number of times agent has been in a space
        self.prev_act_select = None #remember previous selected action (up/down/left/right)
        self.prev_pos = None #remember position from previous turn
        
        #print("New agent created")
        self.steps=0

        






    # Add the latest percepts to list of percepts received so far
    # This function is called by the wumpus simulation and will
    # update the sensory data. The sensor data is placed into a
    # map structured KB for later use
    
    def update(self, percept):
        self.percepts=percept[0:4]
        self.reward=percept[-1]
        i,j=self.position
        #[stench, breeze, glitter, bump, scream]
        if self.position[0] in range(self.max) and self.position[1] in range(self.max):
            self.map[ self.position[0]][self.position[1]]=self.percepts
        # puts the percept at the spot in the map where sensed









    # Since there is no percept for location, the agent has to predict
    # what location it is in based on the direction it was facing
    # when it moved

    def calculateNextPosition(self,action):
        if self.facing=='up':
            self.position = (self.position[0],max(0,self.position[1]-1))
        elif self.facing =='down':
            self.position = (self.position[0],min(self.max-1,self.position[1]+1))
        elif self.facing =='right':
            self.position = (min(self.max-1,self.position[0]+1),self.position[1])
        elif self.facing =='left':
            self.position = (max(0,self.position[0]-1),self.position[1])
        return self.position








    # and the same is true for the direction the agent is facing, it also
    # needs to be calculated based on whether the agent turned left/right
    # and what direction it was facing when it did
    
    def calculateNextDirection(self,action):
        if self.facing=='up':
            if action=='left':
                self.facing = 'left'
            else:
                self.facing = 'right'
        elif self.facing=='down':
            if action=='left':
                self.facing = 'right'
            else:
                self.facing = 'left'
        elif self.facing=='right':
            if action=='left':
                self.facing = 'up'
            else:
                self.facing = 'down'
        elif self.facing=='left':
            if action=='left':
                self.facing = 'down'
            else:
                self.facing = 'up'




    #check for valid actions, i.e. those that remain within the bounds of the map, no need to check invalid moves for safety, etc.
    #valid actions placed in a dictionary, with the action direction (up/down/left/right) as the key and the location of taking that action as the value
    #eg from starting position and moving right would be represented as {'right' : (1, 3)}            
    def getValidActions(self, pos):
        valid_actions = {}
        #move up
        if pos[1] - 1 >= 0:
            valid_actions.update({'up' : (pos[0], pos[1] - 1)})

        #move down
        if pos[1] + 1 < self.max:
            valid_actions.update({'down' : (pos[0], pos[1] + 1)})

        #move right
        if pos[0] + 1 < self.max:
            valid_actions.update({'right': (pos[0] + 1, pos[1])})

        #move left
        if pos[0] - 1 >= 0:
            valid_actions.update({'left' : (pos[0] - 1, pos[1])})

        return valid_actions
    

    #take enumerated models and filter them based on percepts, game rules, etc., return valid models to be used in calculating move probabilities
    #actions - dict {move : location}
    #models - 2d list
    def checkModels(self, actions, models):
        
        #check if models reflect current percepts
        curr_percept = self.map[self.position[0]][self.position[1]]
        new_models = []
        
        #current percepts
        if 'stench' in curr_percept and 'breeze' in curr_percept:
            new_models = [m for m in models if ('p' in m and 'w' in m) or 'pw' in m]
                    
        elif 'stench' in curr_percept and 'breeze' not in curr_percept:
            new_models = [m for m in models if 'w' in m and 'p' not in m and 'pw' not in m]        
            
        elif 'breeze' in curr_percept and 'stench' not in curr_percept:
            new_models = [m for m in models if 'p' in m and 'w' not in m and 'pw' not in m]
            
        elif 'stench' not in curr_percept and 'stench' not in curr_percept:
            new_models = [m for m in models if 'p' not in m and 'w' not in m and 'pw' not in m]
             
        #print(f'First Prune: {new_models}')
        t_models = []
        #eliminate models with multiple wumpi
        for r in new_models:
            w_count = 0 
            for e in r:
                if e == 'w' or e == 'pw':
                    w_count += 1
            if w_count <= 1:
                t_models.append(r)
        
        new_models = t_models
        #print(f'Second: {new_models}') 

        #check move spaces for percepts/visited and remove models that do not fit this
        for col_num, fut_move in enumerate(actions.items()):
            #print(f'TEST: {col_num} {fut_move}')
            fut_percept = self.map[fut_move[1][0]][fut_move[1][1]]
            adj_locs = self.getValidActions(fut_move[1])
            adj_locs = {k:v for k, v in adj_locs.items() if v != self.position}
            #print(f'{fut_move[0]}, Future Percept: {fut_percept}')
            #print(f'Adjacent Locations: {adj_locs}\n')
            
            if any(fut_percept) or (self.visited[fut_move[1][0]][fut_move[1][1]] > 0):
                new_models = [m for m in new_models if m[col_num] == 'n']

            #eliminate models of adjacent spaces with dangers that do not contain percepts & are visited
            for adj_act, adj_loc in adj_locs.items(): 
                adj_percept = self.map[adj_loc[0]][adj_loc[1]]
                #print(f'ADJ: {adj_percept}')
                #print(f'adjloc: {adj_loc}')
                if self.visited[adj_loc[0]][adj_loc[1]] > 0 and not any(self.map[adj_loc[0]][adj_loc[1]]):
                    new_models = [m for m in new_models if m[col_num] == 'n']
                    #print(f'Thrida: {new_models}')
                    
                if ('stench' in curr_percept) and ('stench' in adj_percept) and self.visited[fut_move[1][0]][fut_move[1][1]] == 0:
                    new_models = [m for m in new_models if m[col_num] == 'w' or m[col_num] == 'pw']
                    #print(f'Thridb: {new_models}')               
            

        return new_models



    #enumerates all possible models via dynamic programming
    #fill in symbols for possible models column wise, filled permutatively according to power of the column
    #eg 2 symbols with 2 rooms, 4 combinations: [[0, 0], [1, 0], [0, 1], [1 ,1]]
    #first col alternates symbols by 2**0 (every row), second col alternates by 2**1 (every 2 rows)
    #actions - dict
    def enumerateModels(self, actions):

        num_actions = len(actions)
        symbols = ['n', 'p', 'w', 'pw']
        models = [['' for r in range(num_actions)] for i in range(len(symbols) ** num_actions)]
        
        for col in range(num_actions):
            fill_range = len(symbols) ** col
            fill_count = 0
            sym_count = 0
            for m in range(len(models)):
                models[m][col] = symbols[sym_count]
                
                #checks/resets for fill and symbols counter
                fill_count += 1
                if fill_count >= fill_range: 
                    sym_count += 1
                    fill_count = 0
                
                if sym_count >= len(symbols):
                    sym_count = 0

        return models
        

   
    #count number of dangers in each col (action), divide by total number of models
    #discount safe moves by how often they are visited
    #actions - dict
    #models - 2d list
    def getActionProbs(self, actions, models):
        
        num_actions = len(actions)
        num_models = len(models)
        act_locations = list(actions.values())
        action_probs = [0 for i in range(num_actions)]
        
        #special case of a single model returned
        if num_models == 1:
            for i in range(num_actions):
                if models[0][i] != 'n':
                    action_probs[i] = 0
                else:
                    action_probs[i] = 1
                    action_probs[i] *= 0.9 ** (self.visited[act_locations[i][0]][act_locations[i][1]])

            return action_probs

        #check spaces next to possible moves for previous percepts/visited, update probabilities with this information (specifically pits and unexplored spaces)
        #weight unexplored areas known to be safe more heavily 
        #more danger percepts gets weighted less towards that space

        #counting percepts
        for r in range(num_actions):
            for m in range(num_models):
                if models[m][r] != 'n':
                    action_probs[r] += 1
                
        sum_danger = sum(action_probs)
        #print(f'BEFORE: {action_probs}')
        #print(f'SUM: {sum_danger}')
        
        #altering based on
        for i in range(len(action_probs)):
            adj_locs = self.getValidActions(act_locations[i])
            adj_locs = {k:v for k, v in adj_locs.items() if v != self.position}

            if action_probs[i] > 0:
                action_probs[i] = (action_probs[i] / sum_danger)
            else:
                action_probs[i] = 1
                #number of previous visits
                if self.visited[act_locations[i][0]][act_locations[i][1]]: 
                    action_probs[i] *= 0.9 ** (self.visited[act_locations[i][0]][act_locations[i][1]])

            #additional percepts
            for adj in adj_locs.values():                                         
                if any(self.map[adj[0]][adj[1]]):
                    action_probs[i] *= 0.75
                    
        return action_probs
        
            

    #update facing position based on action chosen, used to rotate char when not facing in direction
    #of intended action
    #action - string of a single action up/down/left/right
    def updateFacingDirection(self, action):
        if (self.facing == 'up' and action == 'down'):
           self.facing = 'right'
           return 'right'

        elif (self.facing == 'down' and action == 'up'):
            self.facing = 'left'
            return 'right'

        elif (self.facing == 'left' and action == 'right'):
            self.facing = 'up'
            return 'right'

        elif (self.facing == 'right' and action == 'left'):
            self.facing = 'down'
            return 'right'
            
        elif self.facing == 'up':
            if action == 'right':
                self.facing = 'right'
                return 'right'
            elif action == 'left':
                self.facing = 'left'
                return 'left'
                
        elif self.facing == 'down':
            if action == 'right':
                self.facing = 'right'
                return 'left'
            elif action == 'left':
                self.facing = 'left'
                return 'right'

        elif self.facing == 'left':
            if action == 'up':
                self.facing = 'up'
                return 'right'
            elif action == 'down':
                self.facing = 'down'
                return 'left'

        elif self.facing == 'right':
            if action == 'up':
                self.facing = 'up'
                return 'left'
            elif action == 'down':
                self.facing = 'down'
                return 'right'









    # this is the function that will pick the next action of
    # the agent. This is the main function that needs to be
    # modified when you design your new intelligent agent
    # right now it is just a random choice agent
    
    def action(self):

        global tr,atr,atrsum
        # test for controlled exit at end of successful gui episode
        #if self.stopTheAgent:
        #    print("Agent has won this episode.")
        #    return 'exit' # will cause the episide to end
        self.steps += 1
        if self.reward in [1000,-1000,-2]: # last one
            #do the MC learning
            tr.append(self.reward)#self.cuml_reward)
            tl.append(self.steps)
            atr.append( sum(tr)/(atrsum+1) )
            atl.append( sum(tl)/(atrsum+1) )
            atrsum+=1
            return
        # test for controlled exit at end of successful gui episode
        if self.stopTheAgent:
            print("Agent has won this episode.")
            return 'exit' # will cause the episide to end
            
        #reflect action -- get the gold!
        if 'glitter' in self.percepts:
            #print("Agent will grab the gold!")
            self.stopTheAgent=True
            return 'grab'
        


        #end pre-included code
        #---------------------------------------------------------------------------------------------------------------------------------------------------
        #start student implementation

        #early intercept to rotate agent to intended direction
        if self.position == self.prev_pos:
            if self.facing == self.prev_act_select:
                #print(f'Prev Act Override')
                self.visited[self.position[0]][self.position[1]] += 1
                self.prev_pos = self.position
                self.calculateNextPosition(self.prev_act_select)
                return 'move'
            else:
                #print(f'Prev Act Override')
                self.prev_pos = self.position
                return self.updateFacingDirection(self.prev_act_select)            

        valid_actions = self.getValidActions(self.position) #get valid actions (do not consider 'left' when on left most tile)
        models = self.enumerateModels(valid_actions) #enumerate ALL possible models
        models = self.checkModels(valid_actions, models) #check models against game rules, check and eliminate models against other known percepts
        #print(f'Fin Models:\n{models}')
        action_probs = self.getActionProbs(valid_actions, models) #get probabilities of taking an action
        #print(f'Action Probs: {action_probs}')
        
        #pick move with highest probability
        max_prob = max(action_probs)
        act_select = []
        for a_p in enumerate(action_probs):
            if a_p[1] >= max_prob:
                act_select.append(a_p)
                
        valid_actions = list(valid_actions.keys())
        #print(f'ACT SELECT: {act_select}\nActions list: {valid_actions}')
        action = valid_actions[ act_select[ randint(0, len(act_select) - 1) ][0] ]
        #print(f'SELECTED ACTION: {action} from {valid_actions}')

        self.prev_act_select = action
        

        #either move of turn to desired direction
        if self.facing == action:
            self.prev_pos = self.position
            self.visited[self.position[0]][self.position[1]] += 1
            self.calculateNextPosition(action)
            return 'move'
        else:
            self.prev_pos = self.position
            return self.updateFacingDirection(action)
         

        #end student code
        #---------------------------------------------------------------------------------------------------------------------
        #start random action selection







        # # choose a random direction, and move          
        # actionSelection = randint(0,1)
        # if actionSelection>0: # there is an 50% chance of moving forward 
        #     action = 'move'
        #     # predict the effect of this
        #     self.calculateNextPosition(action)
        # else: # pick left or right 50%
        #     actionSelection=randint(0,1)
        #     if actionSelection>0:
        #         action = 'left'
        #     else:
        #         action='right'
        #     # predict the effect of this
        #     self.calculateNextDirection(action)
        # #print ("Random agent:",action, "-->",self.position[1],
        # #       self.position[0], self.facing)
        # return action
    
    def plot(self):
        plt.plot(atr)
        plt.title('PMC Agent')
        plt.xlabel('Episode')
        plt.ylabel('ATR')
        plt.show()
        plt.plot(atl)
        plt.title('PMC Agent')
        plt.xlabel('Episode')
        plt.ylabel('ATL')
        plt.show()
        return
