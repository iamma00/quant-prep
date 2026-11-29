# Modify semantics: quantity decrease keeps priority, increase keeps the
# queue slot, and a price change performs a cancel/replace that may trade.
A,1,B,10000,10
A,2,B,10000,5
A,3,S,10010,3
M,1,10000,6
A,4,S,10000,6
A,5,S,10000,2
M,2,10000,10
A,6,S,10000,7
M,2,10001,7
