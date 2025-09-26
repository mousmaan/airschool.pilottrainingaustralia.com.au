from fastapi import APIRouter, Request, Form
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse

navigation_cal_router = APIRouter()
templates = Jinja2Templates(directory="templates")

@navigation_cal_router.get("/navigation_calculation")
async def navigation_calculation_page(request: Request):
    """Display the navigation calculation selection page"""
    return templates.TemplateResponse("navigation_calculation.html", {
        "request": request,
        "title": "Navigation-Calculations"
    })

@navigation_cal_router.post("/navigation_calculation")
async def handle_navigation_selection(request: Request, topic: str = Form(...)):
    """Avaible topics: pressure-density, conversions, daylight, time"""
    
    # Define the route mapping
    route_mapping = {
        "pressure-density": "/density",
        "conversions": "/conversions", 
        "daylight": "/daylight",
        "time": "/time",
        "etp-cp": "/etp_question_page",
        "triangle-of-velocities":"/cross_wind",
        "relative-bearing": "/Relative_bearing/page",
        "safe-endurance-and-total-endurance": "/HEADING_CHANGES",
        "fuel": "/fuel",
        "vertical-navigation": "/Vertical_Navigation",
    }
    
    # Get the redirect URL based on selection
    redirect_url = route_mapping.get(topic, "/")
    
    # Return redirect response
    return RedirectResponse(url=redirect_url, status_code=303)
