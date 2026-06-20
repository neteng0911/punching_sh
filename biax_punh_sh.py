#biaxial punching shear check

import pandas as pd
import math
def load_excel(path, sheet=None):
    return pd.read_excel(path, sheet_name=sheet)


def prepare_forces(df,):
    # Extract N, Mz, My
    
    Name = df["Ονομα"]
    Comb = df["Συνδ."]
    N = df["N (kN)"]
    Mz = df["Mz (kNm)"]
    My = df["My (kNm)"]
    c1 = df["c1"]
    c2 = df["c2"]
    pos = df["pos"]
    axis = df["axis"]
    ssoil = df["ssoil"]

    df = df.copy()

    
    df = df[df["N (kN)"] >= 0].reset_index(drop=True)

    df["Med"] = df[["Mz (kNm)", "My (kNm)"]].abs().max(axis=1)
   

    
    return df



def split_by_element(df):
    
    groups = {name: group for name, group in df.groupby("Ονομα")}
    return groups


def swap_c_values_per_element(df_group): # rotates column axis based on the moment direction
    df = df_group.copy()
    mask = df["axis"] == "c2"

    temp = df.loc[mask, "c1"].copy()
    df.loc[mask, "c1"] = df.loc[mask, "c2"]
    df.loc[mask, "c2"] = temp

    return df


def extract_properties(df2):
    h_slab = df2.loc[0, "h_slab"]
    c = df2.loc[0, "c"]
    bar_diam  = df2.loc[0, "bar_diam"]
    Asx = df2.loc[0, "Asx"]
    Asy = df2.loc[0, "Asy"]
    fck = df2.loc[0, "fck"]

    return h_slab, c, bar_diam, Asx, Asy, fck

# calculate geometric properties of slab
def slab_properties(h_slab, c, bar_diam, Asx, Asy, fck):
    d = h_slab - c - bar_diam *3/2
    rx = Asx*0.001/(1*d) # reinforcement ratio in x direction
    ry = Asy*0.001/(1*d) # reinforcement ratio in y direction
    ri = min (0.02, math.sqrt(rx*ry))
    fcd = 0.85 * fck / 1.5 # design compressive strength of concrete
    print (d)

    
    return d, rx, ry, ri, fcd
# calculate geometric properties based on the column postion and dimension
def k_from_ratio(ratio):

    table = {
        0.5: 0.45,
        1.0: 0.60,
        2.0: 0.70,
        3.0: 0.80
    }

    closest = min(table.keys(), key=lambda x: abs(x - ratio))
    return table[closest]


def geometric_properties(c1, c2, d, pos):

    ratio = c1 / c2
    k = k_from_ratio(ratio)

    W1 = c1**2/2 + c1*c2 + 4*c2*d + 16*d**2 + 2*math.pi*d*c1
    pos = str(pos).strip().upper()

    if pos == "A":
        u1 = 2*(c1+c2) + 2*math.pi*d
        Acont = c1*c2 + 2*d*(c1+c2) + math.pi*d**2
        W = 2*c1 + 2*c2 + 8*d

    elif pos == "B":
        u1 = c1 + 2*c2 + 3*d + math.pi*d
        Acont = c1*c2 + c1*d + 2*c2*d + math.pi*d**2
        W = c2 + 2*c1 + 6*d

    elif pos == "C":
        u1 = c1 + c2 + 2*d + math.pi*d/2
        Acont = c1*c2 + c1*d + c2*d + math.pi*d**2/4
        W = c1 + c2 + 4*d

    u0col = 2*(c1 + c2)
    crit_perim = 2*d
    print(f" k: {k}, W1: {W1}, W: {W}, u1: {u1}, Acont: {Acont}, u0col: {u0col}, crit_perim: {crit_perim}")
    
    return k, W1, W, u1, Acont, u0col, crit_perim

    
# calculate β for Vrdmax check β=1+ΚxMed/Ved x u1/W1 and Vrdc
def beta(Mz, My, Med, Ved, u1, W1, pos,fck, W, d, k, c1, c2, axis):
    if pos == "A":
        beta_vrdmax = 1 + 1.8*((Mz/(Ved*c1))**2 + (((My/Ved)/c2)**2))**0.5 # θεώρηση Mz//c1 όταν axis c1 (δεν κάνει διαφορά γεωμετρικά γιατί είναι εσωτερικό υποστήλωμα)
        beta_vrdc = min( 1 + k * Med / Ved * u1 / W, 0.035*k**1.5*fck**0.5)
    else:
        beta_vrdmax = 1 + k * Med / Ved * u1 / W1
        beta_vrdc = min( 1 + k * Med / Ved * u1 / W, 0.035*k**1.5*fck**0.5)
        
    print (f"pos: {pos}, Mz: {Mz}, My: {My}, Med: {Med}, axis: {axis}, beta_vrdmax: {beta_vrdmax}, beta_vrdc: {beta_vrdc}")
    return beta_vrdmax, beta_vrdc

# calculate Ved and add it to the dataframe
def calculate_Ved(df, Acont):
    df["Ved"] = df["N (kN)"] - df["ssoil"] * Acont
    return df

# calculate ved/u0, vrdmax, vrdc, and check if the design is safe
def check_design(df, fcd, d, u0, u1, W1, W, pos, k, fck, ri, beta_vrdmax, beta_vrdc): 
    #K = min( 2, 1+((200/(d*1000))**0.5))
    K = 1+((200/(d*1000))**0.5)

    df["ved/u0"] = df["Ved"]*beta_vrdmax / (u0 * d)/1000
    df["vrdmax"] = 0.5*fcd*0.6*(1-fck/250)
    df["ved/u1"] = df["Ved"]*beta_vrdc / (u1 * d)/1000
    df["vrdc_min"] = 0.035*fcd**0.5*K**1.5
    vrdc_expr = 0.12 * K * (100 * ri * fck**(1/3))
    df["vrdc/u1"] = df["vrdc_min"].clip(lower=vrdc_expr)
    
    df["safe_vrdmax"] = df["ved/u0"] <= df["vrdmax"]
    df["safe_vrdc"] = df["ved/u1"] <= df["vrdc/u1"]
    if df["safe_vrdmax"].all() and df["safe_vrdc"].all():
        df["design_safe"] = True
    elif not df["safe_vrdmax"].all():
        df["design_safe"] = False
        df["failure_mode"] = "Vrdmax_change slab height"
    elif not df["safe_vrdc"].all():
        df["design_safe"] = False
        df["failure_mode"] = "reinforcement needed"
    
    print(f"{name}: VRdmax OK = {df_sub['safe_vrdmax'].iloc[0]}, VRdc OK = {df_sub['safe_vrdc'].iloc[0]}")
    return df

# Executing

df = pd.read_excel("input.xlsx", sheet_name="Sheet1")
df2 = pd.read_excel("input.xlsx", sheet_name="Sheet2")

df = prepare_forces(df)
groups = split_by_element(df)


extracted_properties = extract_properties(df2)
d, rx, ry, ri, fcd  = slab_properties(*extracted_properties)

for name, df_sub in groups.items():

    # swap c1/c2 based on axis flag for this element
    df_sub = swap_c_values_per_element(df_sub)
    k=0
    W1=0
    W=0
    u1=0
    Acont=0
    u0col=0
    crit_perim=0
    
    # compute geometric properties
    k, W1, W, u1, Acont, u0col, crit_perim = geometric_properties(
        df_sub["c1"].iloc[0],
        df_sub["c2"].iloc[0],
        d,
        df_sub["pos"].iloc[0]
    )
    

    # add them as columns
    df_sub["k"] = k
    df_sub["W1"] = W1
    df_sub["W"] = W
    df_sub["u1"] = u1
    df_sub["Acont"] = Acont
    df_sub["u0col"] = u0col
    df_sub["crit_perim"] = crit_perim
    
    df_sub = calculate_Ved(df_sub, Acont)  
    beta_vrdmax, beta_vrdc = beta(
        
        
        df_sub["Mz (kNm)"].iloc[0],
        df_sub["My (kNm)"].iloc[0],
        df_sub["Med"].iloc[0],
        df_sub["Ved"].iloc[0],
        df_sub["u1"].iloc[0],
        df_sub["W1"].iloc[0],
        df_sub["pos"].iloc[0],
        df2["fck"].iloc[0],
        df_sub["W"].iloc[0],
        d,
        k,
        df_sub["c1"].iloc[0],
        df_sub["c2"].iloc[0],
        df_sub["axis"].iloc[0]
    )
        
 # add them as columns
    df_sub["beta_vrdmax"] = beta_vrdmax
    df_sub["beta_vrdc"] = beta_vrdc
    
    # run design check
    df_sub = check_design(
        df_sub,
        fcd=fcd,
        d=d,
        u0=u0col,
        u1=u1,
        W1=W1,
        W=W,
        pos=df_sub["pos"].iloc[0],
        k=k,
        fck=df2["fck"].iloc[0],
        ri=ri,
        beta_vrdmax=beta_vrdmax,
        beta_vrdc=beta_vrdc
    

    )
    

    groups[name] = df_sub


final = pd.concat(groups.values(), ignore_index=True)
final.to_excel("results2.xlsx", index=False)


