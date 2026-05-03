### APP APP APP ###
### APP APP APP ###
### APP APP APP ###

from mesa.visualization import SolaraViz, Slider, make_plot_component, SpaceRenderer
import solara
from model import OvationModel


# How each agent looks in the grid
def agent_portrayal(agent):
    if agent.state == 1:                #standing
        return {
            "color": "tab:blue",
            "marker": "o",
            "size": 80,
        }
    else:                               #sitting 
        return {      
            "color": "tab:orange",
            "marker": "x",
            "size": 80,
        }


# Sliders / dropdowns shown in GUI
model_params = {
    "width": 20,
    "height": 20,

    "threshold": 0.5,

    "vision_type": {
    "type": "Select",
    "label": "Vision Type",
    "value": "five",
    "values": ["five", "cone"],
},  

    "timing_type": {
    "type": "Select",
    "label": "Timing Type",
    "value": "sync",
    "values": ["sync", "async_random", "async_incentive"],
},  

    "rng": Slider(
        "Random Seed",
        value=42,
        min=1,
        max=100,
        step=1,
    ),
}


# Create one actual model first
model = OvationModel(
    width=20,
    height=20,
    threshold=0.5,
    vision_type="five",
    timing_type="sync",
    rng=42,
)


# Build renderer from the actual model
renderer = (                                     #draw the grid made in MODEL section 
    SpaceRenderer(model, backend="matplotlib")
    .setup_agents(agent_portrayal)
    .render()
)


stand_sit_plot = make_plot_component(["Standing", "Sitting"])
changes_plot = make_plot_component(["Changes"])

def final_scores(model):  # REVISED
    sm_text = "Not reached steady state yet" if model.SM is None else f"{model.SM:.1f}%"
    ie_text = (  # REVISED
        "Not reached steady state yet"
        if model.IE is None
        else (
            "1 (final majority MATCHES initial majority)"
            if model.IE == 1
            else "0 (final majority DOES NOT match initial majority)"
    )
)

    return solara.Markdown(
        f"""
### Final Outcome Scores

**Stick in the Muds (SM):** {sm_text}

**Informational Efficiency (IE):** {ie_text}
"""
    )


page = SolaraViz(                               #Solaraviz runs everything together as an app (running interactive page)
    model,
    renderer,
    model_params=model_params,
    components=[
        stand_sit_plot,
        changes_plot,
        final_scores,
    ],
    name="Standing Ovation Model",
)