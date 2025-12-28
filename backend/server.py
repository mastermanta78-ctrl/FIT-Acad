from fastapi import FastAPI, APIRouter, HTTPException, Depends, Request, Response
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone, timedelta
import bcrypt
import jwt
import httpx

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Configuration
JWT_SECRET = os.environ.get('JWT_SECRET', 'fitacademy_secret_key_2024')
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24 * 7  # 7 days

# Emergent LLM Configuration
EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY')
EMERGENT_LLM_ENDPOINT = "https://api.emergentintegrations.com/v1/chat/completions"

# Stripe Configuration
STRIPE_API_KEY = os.environ.get('STRIPE_API_KEY')

# Create the main app
app = FastAPI(title="FitAcademy API")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ============ MODELS ============

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserProfile(BaseModel):
    age: Optional[int] = None
    height: Optional[float] = None  # in inches
    weight: Optional[float] = None  # in lbs
    sport: Optional[str] = None
    skill_level: Optional[str] = None  # beginner, intermediate, advanced

class UserResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    user_id: str
    email: str
    name: str
    profile: Optional[UserProfile] = None
    is_premium: bool = False
    streak: int = 0
    created_at: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

class Exercise(BaseModel):
    model_config = ConfigDict(extra="ignore")
    exercise_id: str
    name: str
    sport: str
    description: str
    muscle_groups: List[str]
    difficulty: str
    sets: int
    reps: str
    rest_seconds: int
    video_url: Optional[str] = None
    tips: List[str]
    is_premium: bool = False

class WorkoutPlan(BaseModel):
    model_config = ConfigDict(extra="ignore")
    plan_id: str
    user_id: str
    date: str
    exercises: List[Dict[str, Any]]
    completed: bool = False
    sport: str

class ProgressEntry(BaseModel):
    model_config = ConfigDict(extra="ignore")
    entry_id: str
    user_id: str
    date: str
    exercises_completed: int
    workout_completed: bool
    streak: int

class ChatMessage(BaseModel):
    message: str

class ChatResponse(BaseModel):
    response: str
    suggestions: List[str] = []

class SubscriptionRequest(BaseModel):
    origin_url: str

# ============ AUTH HELPERS ============

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())

def create_token(user_id: str) -> str:
    payload = {
        "user_id": user_id,
        "exp": datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

async def get_current_user(request: Request) -> dict:
    auth_header = request.headers.get("Authorization")
    session_token = request.cookies.get("session_token")
    
    token = None
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ")[1]
    elif session_token:
        token = session_token
    
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("user_id")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        user = await db.users.find_one({"user_id": user_id}, {"_id": 0})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

# ============ EXERCISES DATA ============

SPORTS = ["baseball", "hockey", "soccer", "football", "basketball", "track"]

EXERCISES_DB = {
    "baseball": [
        {"name": "Rotational Medicine Ball Throws", "description": "Develop explosive rotational power for hitting", "muscle_groups": ["core", "obliques", "shoulders"], "difficulty": "intermediate", "sets": 3, "reps": "10 each side", "rest_seconds": 60, "tips": ["Keep your core tight", "Explode through your hips", "Follow through completely"], "is_premium": False},
        {"name": "Wrist Curls", "description": "Strengthen forearms for bat speed", "muscle_groups": ["forearms"], "difficulty": "beginner", "sets": 3, "reps": "15", "rest_seconds": 45, "tips": ["Control the movement", "Full range of motion"], "is_premium": False},
        {"name": "Lateral Lunges", "description": "Improve lateral movement for fielding", "muscle_groups": ["quads", "glutes", "adductors"], "difficulty": "beginner", "sets": 3, "reps": "12 each leg", "rest_seconds": 60, "tips": ["Keep chest up", "Push through the heel"], "is_premium": False},
        {"name": "Single-Leg RDL", "description": "Balance and hip stability for throwing", "muscle_groups": ["hamstrings", "glutes", "core"], "difficulty": "intermediate", "sets": 3, "reps": "10 each leg", "rest_seconds": 60, "tips": ["Maintain flat back", "Control the descent"], "is_premium": False},
        {"name": "Band Pull-Aparts", "description": "Shoulder health and posture", "muscle_groups": ["rear delts", "upper back"], "difficulty": "beginner", "sets": 3, "reps": "20", "rest_seconds": 45, "tips": ["Squeeze shoulder blades", "Control both directions"], "is_premium": False},
        {"name": "Deadlifts", "description": "Full body power for hitting", "muscle_groups": ["back", "hamstrings", "glutes"], "difficulty": "advanced", "sets": 4, "reps": "6", "rest_seconds": 120, "tips": ["Brace your core", "Drive through heels"], "is_premium": True},
        {"name": "Pallof Press", "description": "Anti-rotation core strength", "muscle_groups": ["core", "obliques"], "difficulty": "intermediate", "sets": 3, "reps": "12 each side", "rest_seconds": 45, "tips": ["Don't let the band pull you", "Press straight out"], "is_premium": True},
        {"name": "Box Jumps", "description": "Explosive lower body power", "muscle_groups": ["quads", "glutes", "calves"], "difficulty": "intermediate", "sets": 4, "reps": "8", "rest_seconds": 90, "tips": ["Land softly", "Step down, don't jump"], "is_premium": True},
        {"name": "Farmers Walk", "description": "Grip strength and core stability", "muscle_groups": ["forearms", "traps", "core"], "difficulty": "beginner", "sets": 3, "reps": "40 yards", "rest_seconds": 60, "tips": ["Shoulders back", "Walk with purpose"], "is_premium": True},
        {"name": "Cable Woodchops", "description": "Rotational power for swinging", "muscle_groups": ["core", "obliques", "shoulders"], "difficulty": "intermediate", "sets": 3, "reps": "12 each side", "rest_seconds": 60, "tips": ["Rotate from hips", "Keep arms straight"], "is_premium": True},
        {"name": "Bulgarian Split Squats", "description": "Single leg strength and balance", "muscle_groups": ["quads", "glutes", "hamstrings"], "difficulty": "intermediate", "sets": 3, "reps": "10 each leg", "rest_seconds": 90, "tips": ["Keep torso upright", "Control the descent"], "is_premium": True},
        {"name": "Face Pulls", "description": "Shoulder health and posture", "muscle_groups": ["rear delts", "rotator cuff"], "difficulty": "beginner", "sets": 3, "reps": "15", "rest_seconds": 45, "tips": ["Pull to face level", "External rotate at end"], "is_premium": True},
        {"name": "Weighted Dips", "description": "Upper body pushing power", "muscle_groups": ["chest", "triceps", "shoulders"], "difficulty": "advanced", "sets": 4, "reps": "8", "rest_seconds": 90, "tips": ["Control the negative", "Lean slightly forward"], "is_premium": True},
        {"name": "Hip Flexor Stretches", "description": "Maintain hip mobility", "muscle_groups": ["hip flexors"], "difficulty": "beginner", "sets": 2, "reps": "30 seconds each", "rest_seconds": 30, "tips": ["Squeeze glute", "Don't arch back"], "is_premium": True},
        {"name": "Plyo Pushups", "description": "Explosive upper body power", "muscle_groups": ["chest", "triceps", "core"], "difficulty": "advanced", "sets": 3, "reps": "8", "rest_seconds": 90, "tips": ["Explode up", "Land softly"], "is_premium": True},
        {"name": "Reverse Lunges", "description": "Lower body stability", "muscle_groups": ["quads", "glutes"], "difficulty": "beginner", "sets": 3, "reps": "12 each leg", "rest_seconds": 60, "tips": ["Step back with control", "Drive through front heel"], "is_premium": True},
        {"name": "Lat Pulldowns", "description": "Back strength for throwing", "muscle_groups": ["lats", "biceps"], "difficulty": "beginner", "sets": 3, "reps": "12", "rest_seconds": 60, "tips": ["Pull to chest", "Squeeze shoulder blades"], "is_premium": True},
        {"name": "Goblet Squats", "description": "Full body strength foundation", "muscle_groups": ["quads", "glutes", "core"], "difficulty": "beginner", "sets": 3, "reps": "12", "rest_seconds": 60, "tips": ["Chest up", "Knees track over toes"], "is_premium": True},
        {"name": "External Rotation", "description": "Rotator cuff strengthening", "muscle_groups": ["rotator cuff"], "difficulty": "beginner", "sets": 3, "reps": "15 each arm", "rest_seconds": 45, "tips": ["Elbow at 90 degrees", "Control the movement"], "is_premium": True},
        {"name": "Broad Jumps", "description": "Horizontal explosiveness", "muscle_groups": ["quads", "glutes", "calves"], "difficulty": "intermediate", "sets": 4, "reps": "6", "rest_seconds": 90, "tips": ["Swing arms", "Land soft and stable"], "is_premium": True},
        {"name": "Prone Ys", "description": "Lower trap activation", "muscle_groups": ["lower traps", "rear delts"], "difficulty": "beginner", "sets": 3, "reps": "15", "rest_seconds": 45, "tips": ["Thumbs up", "Lift with control"], "is_premium": True},
        {"name": "Hip Thrusts", "description": "Glute power for base running", "muscle_groups": ["glutes", "hamstrings"], "difficulty": "intermediate", "sets": 3, "reps": "12", "rest_seconds": 60, "tips": ["Squeeze at top", "Don't hyperextend back"], "is_premium": True},
        {"name": "Tricep Pushdowns", "description": "Arm strength for throwing", "muscle_groups": ["triceps"], "difficulty": "beginner", "sets": 3, "reps": "15", "rest_seconds": 45, "tips": ["Elbows fixed", "Full extension"], "is_premium": True},
        {"name": "Step Ups", "description": "Single leg strength", "muscle_groups": ["quads", "glutes"], "difficulty": "beginner", "sets": 3, "reps": "10 each leg", "rest_seconds": 60, "tips": ["Drive through heel", "No push off back foot"], "is_premium": True},
        {"name": "Cable Rows", "description": "Back strength and posture", "muscle_groups": ["lats", "rhomboids", "biceps"], "difficulty": "beginner", "sets": 3, "reps": "12", "rest_seconds": 60, "tips": ["Squeeze shoulder blades", "Keep chest up"], "is_premium": True},
        {"name": "Planks", "description": "Core stability foundation", "muscle_groups": ["core", "shoulders"], "difficulty": "beginner", "sets": 3, "reps": "45 seconds", "rest_seconds": 45, "tips": ["Straight line from head to heels", "Engage glutes"], "is_premium": True},
        {"name": "Dumbbell Shoulder Press", "description": "Overhead strength", "muscle_groups": ["shoulders", "triceps"], "difficulty": "intermediate", "sets": 3, "reps": "10", "rest_seconds": 60, "tips": ["Core tight", "Full range of motion"], "is_premium": True},
        {"name": "Calf Raises", "description": "Ankle strength and explosiveness", "muscle_groups": ["calves"], "difficulty": "beginner", "sets": 3, "reps": "20", "rest_seconds": 45, "tips": ["Full stretch at bottom", "Pause at top"], "is_premium": True},
        {"name": "Russian Twists", "description": "Rotational core endurance", "muscle_groups": ["obliques", "core"], "difficulty": "intermediate", "sets": 3, "reps": "20 each side", "rest_seconds": 45, "tips": ["Keep feet off ground", "Rotate fully"], "is_premium": True},
        {"name": "Incline Bench Press", "description": "Upper chest and shoulder strength", "muscle_groups": ["chest", "shoulders", "triceps"], "difficulty": "intermediate", "sets": 4, "reps": "8", "rest_seconds": 90, "tips": ["Control the weight", "Touch chest lightly"], "is_premium": True},
    ],
    "hockey": [
        {"name": "Lateral Bounds", "description": "Explosive side-to-side power for skating", "muscle_groups": ["quads", "glutes", "adductors"], "difficulty": "intermediate", "sets": 4, "reps": "8 each side", "rest_seconds": 60, "tips": ["Land softly", "Explode laterally", "Control landing"], "is_premium": False},
        {"name": "Goblet Squats", "description": "Lower body foundation for skating power", "muscle_groups": ["quads", "glutes", "core"], "difficulty": "beginner", "sets": 3, "reps": "12", "rest_seconds": 60, "tips": ["Chest up", "Knees track over toes"], "is_premium": False},
        {"name": "Copenhagen Planks", "description": "Groin strength for skating stride", "muscle_groups": ["adductors", "core"], "difficulty": "intermediate", "sets": 3, "reps": "30 seconds each side", "rest_seconds": 45, "tips": ["Keep hips level", "Squeeze inner thigh"], "is_premium": False},
        {"name": "Stick Handling Wrist Curls", "description": "Wrist strength for puck control", "muscle_groups": ["forearms", "wrists"], "difficulty": "beginner", "sets": 3, "reps": "15", "rest_seconds": 45, "tips": ["Control the movement", "Full range of motion"], "is_premium": False},
        {"name": "Single Leg Glute Bridges", "description": "Hip stability and power", "muscle_groups": ["glutes", "hamstrings"], "difficulty": "beginner", "sets": 3, "reps": "12 each leg", "rest_seconds": 60, "tips": ["Squeeze glute at top", "Keep hips level"], "is_premium": False},
        {"name": "Front Squats", "description": "Quad dominant for skating power", "muscle_groups": ["quads", "glutes", "core"], "difficulty": "advanced", "sets": 4, "reps": "6", "rest_seconds": 120, "tips": ["Elbows high", "Core tight"], "is_premium": True},
        {"name": "Skater Jumps", "description": "Single leg power and balance", "muscle_groups": ["quads", "glutes", "adductors"], "difficulty": "intermediate", "sets": 3, "reps": "10 each side", "rest_seconds": 60, "tips": ["Land quietly", "Control the landing"], "is_premium": True},
        {"name": "Sled Pushes", "description": "Lower body power and conditioning", "muscle_groups": ["quads", "glutes", "calves"], "difficulty": "intermediate", "sets": 4, "reps": "30 yards", "rest_seconds": 90, "tips": ["Stay low", "Drive through toes"], "is_premium": True},
        {"name": "Cable Chops", "description": "Rotational power for shooting", "muscle_groups": ["core", "obliques"], "difficulty": "intermediate", "sets": 3, "reps": "12 each side", "rest_seconds": 60, "tips": ["Rotate from hips", "Arms stay straight"], "is_premium": True},
        {"name": "Trap Bar Deadlifts", "description": "Full body power", "muscle_groups": ["back", "hamstrings", "glutes"], "difficulty": "intermediate", "sets": 4, "reps": "6", "rest_seconds": 120, "tips": ["Push floor away", "Squeeze glutes at top"], "is_premium": True},
        {"name": "Reverse Nordic Curls", "description": "Quad strength and knee health", "muscle_groups": ["quads"], "difficulty": "advanced", "sets": 3, "reps": "8", "rest_seconds": 60, "tips": ["Lean back slowly", "Control the movement"], "is_premium": True},
        {"name": "Battle Ropes", "description": "Upper body conditioning and grip", "muscle_groups": ["shoulders", "core", "forearms"], "difficulty": "intermediate", "sets": 4, "reps": "30 seconds", "rest_seconds": 60, "tips": ["Keep waves consistent", "Engage core"], "is_premium": True},
        {"name": "Hip Adductor Machine", "description": "Groin strength for skating", "muscle_groups": ["adductors"], "difficulty": "beginner", "sets": 3, "reps": "15", "rest_seconds": 45, "tips": ["Control both phases", "Squeeze at top"], "is_premium": True},
        {"name": "Pull Ups", "description": "Upper body pulling strength", "muscle_groups": ["lats", "biceps", "core"], "difficulty": "intermediate", "sets": 3, "reps": "8", "rest_seconds": 90, "tips": ["Full hang", "Chin over bar"], "is_premium": True},
        {"name": "Box Step Overs", "description": "Lateral movement and conditioning", "muscle_groups": ["quads", "glutes"], "difficulty": "intermediate", "sets": 3, "reps": "20 total", "rest_seconds": 60, "tips": ["Stay low", "Quick feet"], "is_premium": True},
        {"name": "Landmine Presses", "description": "Pressing power for checking", "muscle_groups": ["chest", "shoulders", "core"], "difficulty": "intermediate", "sets": 3, "reps": "10 each arm", "rest_seconds": 60, "tips": ["Drive from legs", "Follow through"], "is_premium": True},
        {"name": "Nordic Hamstring Curls", "description": "Hamstring strength and injury prevention", "muscle_groups": ["hamstrings"], "difficulty": "advanced", "sets": 3, "reps": "6", "rest_seconds": 90, "tips": ["Control the descent", "Use hands to push back up"], "is_premium": True},
        {"name": "Lateral Lunges", "description": "Hip mobility and lateral strength", "muscle_groups": ["quads", "glutes", "adductors"], "difficulty": "beginner", "sets": 3, "reps": "10 each side", "rest_seconds": 60, "tips": ["Push hips back", "Keep chest up"], "is_premium": True},
        {"name": "Medicine Ball Slams", "description": "Upper body power and conditioning", "muscle_groups": ["lats", "core", "shoulders"], "difficulty": "intermediate", "sets": 3, "reps": "12", "rest_seconds": 60, "tips": ["Slam with force", "Catch on bounce"], "is_premium": True},
        {"name": "Suitcase Carries", "description": "Core stability and grip strength", "muscle_groups": ["core", "forearms", "traps"], "difficulty": "beginner", "sets": 3, "reps": "40 yards each side", "rest_seconds": 60, "tips": ["Don't lean to the side", "Shoulders level"], "is_premium": True},
        {"name": "Cossack Squats", "description": "Hip mobility and adductor strength", "muscle_groups": ["adductors", "quads", "glutes"], "difficulty": "intermediate", "sets": 3, "reps": "8 each side", "rest_seconds": 60, "tips": ["Keep chest up", "Heel stays down"], "is_premium": True},
        {"name": "Bench Press", "description": "Upper body pushing power", "muscle_groups": ["chest", "triceps", "shoulders"], "difficulty": "intermediate", "sets": 4, "reps": "8", "rest_seconds": 90, "tips": ["Arch back slightly", "Touch chest"], "is_premium": True},
        {"name": "Single Arm Rows", "description": "Back strength and core stability", "muscle_groups": ["lats", "rhomboids", "core"], "difficulty": "beginner", "sets": 3, "reps": "10 each arm", "rest_seconds": 60, "tips": ["Pull to hip", "Don't rotate body"], "is_premium": True},
        {"name": "Dead Bugs", "description": "Core stability and coordination", "muscle_groups": ["core"], "difficulty": "beginner", "sets": 3, "reps": "10 each side", "rest_seconds": 45, "tips": ["Keep lower back flat", "Move opposite limbs"], "is_premium": True},
        {"name": "Kettlebell Swings", "description": "Hip power and conditioning", "muscle_groups": ["glutes", "hamstrings", "core"], "difficulty": "intermediate", "sets": 4, "reps": "15", "rest_seconds": 60, "tips": ["Hinge at hips", "Snap hips forward"], "is_premium": True},
        {"name": "Tempo Squats", "description": "Time under tension for strength", "muscle_groups": ["quads", "glutes"], "difficulty": "intermediate", "sets": 3, "reps": "8", "rest_seconds": 90, "tips": ["3 seconds down", "Pause at bottom"], "is_premium": True},
        {"name": "Face Pulls", "description": "Shoulder health and posture", "muscle_groups": ["rear delts", "rotator cuff"], "difficulty": "beginner", "sets": 3, "reps": "15", "rest_seconds": 45, "tips": ["Pull to face", "External rotate"], "is_premium": True},
        {"name": "Hip Abductor Machine", "description": "Hip stability for skating", "muscle_groups": ["glute med", "hip abductors"], "difficulty": "beginner", "sets": 3, "reps": "15", "rest_seconds": 45, "tips": ["Control the movement", "Squeeze at end"], "is_premium": True},
        {"name": "Romanian Deadlifts", "description": "Hamstring and glute strength", "muscle_groups": ["hamstrings", "glutes", "lower back"], "difficulty": "intermediate", "sets": 3, "reps": "10", "rest_seconds": 90, "tips": ["Hinge at hips", "Slight knee bend"], "is_premium": True},
        {"name": "Plank Variations", "description": "Core endurance and stability", "muscle_groups": ["core", "shoulders"], "difficulty": "beginner", "sets": 3, "reps": "45 seconds", "rest_seconds": 45, "tips": ["Keep body straight", "Breathe normally"], "is_premium": True},
    ],
    "soccer": [
        {"name": "Bulgarian Split Squats", "description": "Single leg strength for kicking power", "muscle_groups": ["quads", "glutes", "hamstrings"], "difficulty": "intermediate", "sets": 3, "reps": "10 each leg", "rest_seconds": 90, "tips": ["Keep torso upright", "Control the descent"], "is_premium": False},
        {"name": "Box Jumps", "description": "Explosive jumping for headers", "muscle_groups": ["quads", "glutes", "calves"], "difficulty": "intermediate", "sets": 4, "reps": "8", "rest_seconds": 90, "tips": ["Land softly", "Step down"], "is_premium": False},
        {"name": "Nordic Curls", "description": "Hamstring injury prevention", "muscle_groups": ["hamstrings"], "difficulty": "advanced", "sets": 3, "reps": "6", "rest_seconds": 90, "tips": ["Control descent", "Use hands to catch"], "is_premium": False},
        {"name": "Copenhagen Planks", "description": "Adductor strength for cutting", "muscle_groups": ["adductors", "core"], "difficulty": "intermediate", "sets": 3, "reps": "30 seconds each", "rest_seconds": 45, "tips": ["Hips level", "Squeeze inner thigh"], "is_premium": False},
        {"name": "Single Leg Calf Raises", "description": "Ankle strength and power", "muscle_groups": ["calves"], "difficulty": "beginner", "sets": 3, "reps": "15 each leg", "rest_seconds": 45, "tips": ["Full range of motion", "Balance without support"], "is_premium": False},
        {"name": "Hip Thrusts", "description": "Glute power for sprinting", "muscle_groups": ["glutes", "hamstrings"], "difficulty": "intermediate", "sets": 4, "reps": "10", "rest_seconds": 60, "tips": ["Squeeze at top", "Drive through heels"], "is_premium": True},
        {"name": "Trap Bar Deadlifts", "description": "Full body strength", "muscle_groups": ["back", "hamstrings", "glutes"], "difficulty": "intermediate", "sets": 4, "reps": "6", "rest_seconds": 120, "tips": ["Push floor away", "Lockout at top"], "is_premium": True},
        {"name": "Lateral Bounds", "description": "Change of direction power", "muscle_groups": ["quads", "glutes", "adductors"], "difficulty": "intermediate", "sets": 4, "reps": "8 each side", "rest_seconds": 60, "tips": ["Explode laterally", "Stick the landing"], "is_premium": True},
        {"name": "Cable Woodchops", "description": "Core rotation for kicking", "muscle_groups": ["core", "obliques"], "difficulty": "intermediate", "sets": 3, "reps": "12 each side", "rest_seconds": 60, "tips": ["Rotate from hips", "Arms straight"], "is_premium": True},
        {"name": "Single Leg RDL", "description": "Balance and hamstring strength", "muscle_groups": ["hamstrings", "glutes", "core"], "difficulty": "intermediate", "sets": 3, "reps": "10 each leg", "rest_seconds": 60, "tips": ["Maintain flat back", "Control the descent"], "is_premium": True},
        {"name": "Sled Pushes", "description": "Sprint conditioning and leg drive", "muscle_groups": ["quads", "glutes", "calves"], "difficulty": "intermediate", "sets": 4, "reps": "30 yards", "rest_seconds": 90, "tips": ["Stay low", "Drive through toes"], "is_premium": True},
        {"name": "Goblet Squats", "description": "Lower body foundation", "muscle_groups": ["quads", "glutes", "core"], "difficulty": "beginner", "sets": 3, "reps": "12", "rest_seconds": 60, "tips": ["Chest up", "Depth below parallel"], "is_premium": True},
        {"name": "Plank to Push Up", "description": "Core and upper body integration", "muscle_groups": ["core", "chest", "triceps"], "difficulty": "intermediate", "sets": 3, "reps": "10 total", "rest_seconds": 60, "tips": ["Minimize hip rotation", "Controlled movement"], "is_premium": True},
        {"name": "Leg Curls", "description": "Isolated hamstring work", "muscle_groups": ["hamstrings"], "difficulty": "beginner", "sets": 3, "reps": "12", "rest_seconds": 45, "tips": ["Control both phases", "Don't use momentum"], "is_premium": True},
        {"name": "Broad Jumps", "description": "Horizontal power", "muscle_groups": ["quads", "glutes", "calves"], "difficulty": "intermediate", "sets": 4, "reps": "6", "rest_seconds": 90, "tips": ["Swing arms", "Stick landing"], "is_premium": True},
        {"name": "Anti-Rotation Presses", "description": "Core stability for balance", "muscle_groups": ["core", "obliques"], "difficulty": "intermediate", "sets": 3, "reps": "10 each side", "rest_seconds": 45, "tips": ["Don't let cable rotate you", "Press straight out"], "is_premium": True},
        {"name": "Lunges", "description": "Lower body strength", "muscle_groups": ["quads", "glutes", "hamstrings"], "difficulty": "beginner", "sets": 3, "reps": "10 each leg", "rest_seconds": 60, "tips": ["Knee over ankle", "Control descent"], "is_premium": True},
        {"name": "Push Ups", "description": "Upper body strength", "muscle_groups": ["chest", "triceps", "core"], "difficulty": "beginner", "sets": 3, "reps": "15", "rest_seconds": 60, "tips": ["Body straight", "Chest to floor"], "is_premium": True},
        {"name": "Glute Bridges", "description": "Glute activation", "muscle_groups": ["glutes", "hamstrings"], "difficulty": "beginner", "sets": 3, "reps": "15", "rest_seconds": 45, "tips": ["Squeeze at top", "Drive through heels"], "is_premium": True},
        {"name": "Mountain Climbers", "description": "Core and conditioning", "muscle_groups": ["core", "hip flexors"], "difficulty": "intermediate", "sets": 3, "reps": "30 seconds", "rest_seconds": 45, "tips": ["Keep hips low", "Quick transitions"], "is_premium": True},
        {"name": "Romanian Deadlifts", "description": "Hamstring and hip hinge", "muscle_groups": ["hamstrings", "glutes", "lower back"], "difficulty": "intermediate", "sets": 3, "reps": "10", "rest_seconds": 90, "tips": ["Slight knee bend", "Hinge at hips"], "is_premium": True},
        {"name": "Lateral Lunges", "description": "Hip mobility and strength", "muscle_groups": ["quads", "glutes", "adductors"], "difficulty": "beginner", "sets": 3, "reps": "10 each side", "rest_seconds": 60, "tips": ["Push hips back", "Keep chest up"], "is_premium": True},
        {"name": "Russian Twists", "description": "Rotational core strength", "muscle_groups": ["obliques", "core"], "difficulty": "intermediate", "sets": 3, "reps": "20 total", "rest_seconds": 45, "tips": ["Rotate fully", "Feet can be elevated"], "is_premium": True},
        {"name": "Step Ups", "description": "Single leg strength", "muscle_groups": ["quads", "glutes"], "difficulty": "beginner", "sets": 3, "reps": "10 each leg", "rest_seconds": 60, "tips": ["Drive through heel", "Control descent"], "is_premium": True},
        {"name": "Inverted Rows", "description": "Back strength and posture", "muscle_groups": ["back", "biceps", "core"], "difficulty": "beginner", "sets": 3, "reps": "12", "rest_seconds": 60, "tips": ["Pull chest to bar", "Keep body straight"], "is_premium": True},
        {"name": "Hip Flexor Stretches", "description": "Hip mobility maintenance", "muscle_groups": ["hip flexors"], "difficulty": "beginner", "sets": 2, "reps": "30 seconds each", "rest_seconds": 30, "tips": ["Squeeze glute", "Don't arch back"], "is_premium": True},
        {"name": "Plank Hold", "description": "Core endurance", "muscle_groups": ["core", "shoulders"], "difficulty": "beginner", "sets": 3, "reps": "45 seconds", "rest_seconds": 45, "tips": ["Body straight", "Engage glutes"], "is_premium": True},
        {"name": "Dumbbell Press", "description": "Chest and shoulder strength", "muscle_groups": ["chest", "shoulders", "triceps"], "difficulty": "intermediate", "sets": 3, "reps": "10", "rest_seconds": 60, "tips": ["Control the weight", "Full range of motion"], "is_premium": True},
        {"name": "Wall Sits", "description": "Quad endurance", "muscle_groups": ["quads"], "difficulty": "beginner", "sets": 3, "reps": "45 seconds", "rest_seconds": 60, "tips": ["90 degree knees", "Back flat on wall"], "is_premium": True},
        {"name": "Calf Raises", "description": "Lower leg strength", "muscle_groups": ["calves"], "difficulty": "beginner", "sets": 3, "reps": "20", "rest_seconds": 45, "tips": ["Full stretch at bottom", "Squeeze at top"], "is_premium": True},
    ],
    "football": [
        {"name": "Power Cleans", "description": "Explosive total body power", "muscle_groups": ["back", "traps", "legs", "core"], "difficulty": "advanced", "sets": 4, "reps": "5", "rest_seconds": 120, "tips": ["Explosive hip extension", "Catch in front rack"], "is_premium": False},
        {"name": "Back Squats", "description": "Lower body strength foundation", "muscle_groups": ["quads", "glutes", "hamstrings", "core"], "difficulty": "intermediate", "sets": 4, "reps": "6", "rest_seconds": 120, "tips": ["Depth below parallel", "Drive through heels"], "is_premium": False},
        {"name": "Bench Press", "description": "Upper body pushing power", "muscle_groups": ["chest", "triceps", "shoulders"], "difficulty": "intermediate", "sets": 4, "reps": "8", "rest_seconds": 90, "tips": ["Touch chest", "Explosive press"], "is_premium": False},
        {"name": "Pro Agility Drill", "description": "Change of direction speed", "muscle_groups": ["quads", "glutes", "calves"], "difficulty": "intermediate", "sets": 4, "reps": "4", "rest_seconds": 90, "tips": ["Low stance", "Explode out of cuts"], "is_premium": False},
        {"name": "Farmers Walk", "description": "Grip strength and core stability", "muscle_groups": ["forearms", "traps", "core"], "difficulty": "beginner", "sets": 3, "reps": "40 yards", "rest_seconds": 60, "tips": ["Shoulders back", "Quick steps"], "is_premium": False},
        {"name": "Deadlifts", "description": "Full body posterior chain power", "muscle_groups": ["back", "hamstrings", "glutes", "core"], "difficulty": "advanced", "sets": 4, "reps": "5", "rest_seconds": 120, "tips": ["Brace core", "Drive through heels"], "is_premium": True},
        {"name": "Box Jumps", "description": "Explosive lower body power", "muscle_groups": ["quads", "glutes", "calves"], "difficulty": "intermediate", "sets": 4, "reps": "6", "rest_seconds": 90, "tips": ["Land softly", "Step down"], "is_premium": True},
        {"name": "Hang Cleans", "description": "Hip explosiveness", "muscle_groups": ["back", "traps", "hips"], "difficulty": "advanced", "sets": 4, "reps": "5", "rest_seconds": 120, "tips": ["Violent hip extension", "Pull under quickly"], "is_premium": True},
        {"name": "Sled Pushes", "description": "Leg drive and conditioning", "muscle_groups": ["quads", "glutes", "calves"], "difficulty": "intermediate", "sets": 4, "reps": "30 yards", "rest_seconds": 90, "tips": ["Stay low", "45 degree body angle"], "is_premium": True},
        {"name": "Incline Bench Press", "description": "Upper chest and shoulder power", "muscle_groups": ["chest", "shoulders", "triceps"], "difficulty": "intermediate", "sets": 4, "reps": "8", "rest_seconds": 90, "tips": ["Control the descent", "Explosive press"], "is_premium": True},
        {"name": "Bulgarian Split Squats", "description": "Single leg strength", "muscle_groups": ["quads", "glutes", "hamstrings"], "difficulty": "intermediate", "sets": 3, "reps": "10 each leg", "rest_seconds": 90, "tips": ["Torso upright", "Control descent"], "is_premium": True},
        {"name": "Barbell Rows", "description": "Back strength for blocking", "muscle_groups": ["back", "biceps", "rear delts"], "difficulty": "intermediate", "sets": 4, "reps": "8", "rest_seconds": 90, "tips": ["Pull to belly button", "Squeeze shoulder blades"], "is_premium": True},
        {"name": "Medicine Ball Throws", "description": "Upper body power", "muscle_groups": ["chest", "shoulders", "core"], "difficulty": "intermediate", "sets": 4, "reps": "8", "rest_seconds": 60, "tips": ["Explosive throw", "Follow through"], "is_premium": True},
        {"name": "Romanian Deadlifts", "description": "Hamstring and glute strength", "muscle_groups": ["hamstrings", "glutes", "lower back"], "difficulty": "intermediate", "sets": 3, "reps": "10", "rest_seconds": 90, "tips": ["Hinge at hips", "Slight knee bend"], "is_premium": True},
        {"name": "Weighted Dips", "description": "Tricep and chest power", "muscle_groups": ["triceps", "chest", "shoulders"], "difficulty": "advanced", "sets": 3, "reps": "8", "rest_seconds": 90, "tips": ["Control the negative", "Lean slightly forward"], "is_premium": True},
        {"name": "Lateral Bounds", "description": "Lateral explosiveness", "muscle_groups": ["quads", "glutes", "adductors"], "difficulty": "intermediate", "sets": 4, "reps": "8 each side", "rest_seconds": 60, "tips": ["Explode sideways", "Stick landing"], "is_premium": True},
        {"name": "Pallof Press", "description": "Anti-rotation core strength", "muscle_groups": ["core", "obliques"], "difficulty": "intermediate", "sets": 3, "reps": "10 each side", "rest_seconds": 45, "tips": ["Resist rotation", "Press straight out"], "is_premium": True},
        {"name": "Pull Ups", "description": "Upper body pulling strength", "muscle_groups": ["lats", "biceps", "core"], "difficulty": "intermediate", "sets": 3, "reps": "max", "rest_seconds": 90, "tips": ["Full hang", "Chin over bar"], "is_premium": True},
        {"name": "Front Squats", "description": "Quad dominant strength", "muscle_groups": ["quads", "glutes", "core"], "difficulty": "advanced", "sets": 4, "reps": "6", "rest_seconds": 120, "tips": ["Elbows high", "Stay upright"], "is_premium": True},
        {"name": "Face Pulls", "description": "Shoulder health and posture", "muscle_groups": ["rear delts", "rotator cuff"], "difficulty": "beginner", "sets": 3, "reps": "15", "rest_seconds": 45, "tips": ["Pull to face", "External rotate"], "is_premium": True},
        {"name": "Hip Thrusts", "description": "Glute power", "muscle_groups": ["glutes", "hamstrings"], "difficulty": "intermediate", "sets": 3, "reps": "12", "rest_seconds": 60, "tips": ["Squeeze at top", "Drive through heels"], "is_premium": True},
        {"name": "Overhead Press", "description": "Pressing power overhead", "muscle_groups": ["shoulders", "triceps", "core"], "difficulty": "intermediate", "sets": 4, "reps": "8", "rest_seconds": 90, "tips": ["Core tight", "Full lockout"], "is_premium": True},
        {"name": "Battle Ropes", "description": "Conditioning and grip", "muscle_groups": ["shoulders", "core", "forearms"], "difficulty": "intermediate", "sets": 4, "reps": "30 seconds", "rest_seconds": 60, "tips": ["Keep waves big", "Engage core"], "is_premium": True},
        {"name": "Trap Bar Deadlifts", "description": "Lower body power", "muscle_groups": ["quads", "glutes", "back"], "difficulty": "intermediate", "sets": 4, "reps": "6", "rest_seconds": 120, "tips": ["Push floor away", "Lockout strong"], "is_premium": True},
        {"name": "Tricep Pushdowns", "description": "Arm strength for stiff arms", "muscle_groups": ["triceps"], "difficulty": "beginner", "sets": 3, "reps": "15", "rest_seconds": 45, "tips": ["Elbows fixed", "Full extension"], "is_premium": True},
        {"name": "Lunges", "description": "Single leg strength and balance", "muscle_groups": ["quads", "glutes", "hamstrings"], "difficulty": "beginner", "sets": 3, "reps": "10 each leg", "rest_seconds": 60, "tips": ["Knee over ankle", "Control movement"], "is_premium": True},
        {"name": "Cable Rows", "description": "Back strength", "muscle_groups": ["lats", "rhomboids", "biceps"], "difficulty": "beginner", "sets": 3, "reps": "12", "rest_seconds": 60, "tips": ["Pull to belly", "Squeeze shoulder blades"], "is_premium": True},
        {"name": "Plank Holds", "description": "Core endurance", "muscle_groups": ["core", "shoulders"], "difficulty": "beginner", "sets": 3, "reps": "60 seconds", "rest_seconds": 45, "tips": ["Body straight", "Engage glutes"], "is_premium": True},
        {"name": "Calf Raises", "description": "Lower leg strength", "muscle_groups": ["calves"], "difficulty": "beginner", "sets": 3, "reps": "20", "rest_seconds": 45, "tips": ["Full range of motion", "Pause at top"], "is_premium": True},
        {"name": "Shoulder Shrugs", "description": "Neck protection muscles", "muscle_groups": ["traps"], "difficulty": "beginner", "sets": 3, "reps": "15", "rest_seconds": 45, "tips": ["Shrug straight up", "Hold at top"], "is_premium": True},
    ],
    "basketball": [
        {"name": "Depth Jumps", "description": "Reactive jumping power", "muscle_groups": ["quads", "glutes", "calves"], "difficulty": "advanced", "sets": 4, "reps": "6", "rest_seconds": 120, "tips": ["Minimal ground contact", "Explode upward"], "is_premium": False},
        {"name": "Bulgarian Split Squats", "description": "Single leg strength for jumping", "muscle_groups": ["quads", "glutes", "hamstrings"], "difficulty": "intermediate", "sets": 3, "reps": "10 each leg", "rest_seconds": 90, "tips": ["Torso upright", "Control descent"], "is_premium": False},
        {"name": "Lateral Bounds", "description": "Lateral quickness and power", "muscle_groups": ["quads", "glutes", "adductors"], "difficulty": "intermediate", "sets": 4, "reps": "8 each side", "rest_seconds": 60, "tips": ["Explode sideways", "Stick the landing"], "is_premium": False},
        {"name": "Core Rotation with Band", "description": "Rotational power for passing", "muscle_groups": ["core", "obliques"], "difficulty": "intermediate", "sets": 3, "reps": "12 each side", "rest_seconds": 45, "tips": ["Rotate from hips", "Control both directions"], "is_premium": False},
        {"name": "Single Leg Calf Raises", "description": "Ankle strength for jumping", "muscle_groups": ["calves"], "difficulty": "beginner", "sets": 3, "reps": "15 each leg", "rest_seconds": 45, "tips": ["Full range", "Balance without support"], "is_premium": False},
        {"name": "Trap Bar Deadlifts", "description": "Full body power for jumping", "muscle_groups": ["quads", "glutes", "back", "hamstrings"], "difficulty": "intermediate", "sets": 4, "reps": "6", "rest_seconds": 120, "tips": ["Push floor away", "Lockout strong"], "is_premium": True},
        {"name": "Box Jumps", "description": "Vertical explosiveness", "muscle_groups": ["quads", "glutes", "calves"], "difficulty": "intermediate", "sets": 4, "reps": "8", "rest_seconds": 90, "tips": ["Land softly", "Step down"], "is_premium": True},
        {"name": "Hip Thrusts", "description": "Glute power for jumping", "muscle_groups": ["glutes", "hamstrings"], "difficulty": "intermediate", "sets": 4, "reps": "10", "rest_seconds": 60, "tips": ["Squeeze at top", "Drive through heels"], "is_premium": True},
        {"name": "Goblet Squats", "description": "Lower body strength foundation", "muscle_groups": ["quads", "glutes", "core"], "difficulty": "beginner", "sets": 3, "reps": "12", "rest_seconds": 60, "tips": ["Chest up", "Below parallel"], "is_premium": True},
        {"name": "Nordic Curls", "description": "Hamstring strength and injury prevention", "muscle_groups": ["hamstrings"], "difficulty": "advanced", "sets": 3, "reps": "6", "rest_seconds": 90, "tips": ["Control descent", "Use hands to catch"], "is_premium": True},
        {"name": "Medicine Ball Chest Pass", "description": "Upper body power for passing", "muscle_groups": ["chest", "shoulders", "triceps"], "difficulty": "intermediate", "sets": 3, "reps": "10", "rest_seconds": 60, "tips": ["Explosive push", "Follow through"], "is_premium": True},
        {"name": "Single Leg RDL", "description": "Balance and hamstring strength", "muscle_groups": ["hamstrings", "glutes", "core"], "difficulty": "intermediate", "sets": 3, "reps": "10 each leg", "rest_seconds": 60, "tips": ["Flat back", "Control descent"], "is_premium": True},
        {"name": "Skater Jumps", "description": "Lateral power and balance", "muscle_groups": ["quads", "glutes", "adductors"], "difficulty": "intermediate", "sets": 4, "reps": "8 each side", "rest_seconds": 60, "tips": ["Explode laterally", "Stick landing"], "is_premium": True},
        {"name": "Pull Ups", "description": "Upper body pulling strength", "muscle_groups": ["lats", "biceps", "core"], "difficulty": "intermediate", "sets": 3, "reps": "max", "rest_seconds": 90, "tips": ["Full hang", "Chin over bar"], "is_premium": True},
        {"name": "Copenhagen Planks", "description": "Groin strength for lateral movement", "muscle_groups": ["adductors", "core"], "difficulty": "intermediate", "sets": 3, "reps": "30 seconds each", "rest_seconds": 45, "tips": ["Hips level", "Squeeze inner thigh"], "is_premium": True},
        {"name": "Overhead Press", "description": "Shoulder strength for rebounds", "muscle_groups": ["shoulders", "triceps", "core"], "difficulty": "intermediate", "sets": 3, "reps": "10", "rest_seconds": 60, "tips": ["Core tight", "Full lockout"], "is_premium": True},
        {"name": "Broad Jumps", "description": "Horizontal power", "muscle_groups": ["quads", "glutes", "calves"], "difficulty": "intermediate", "sets": 4, "reps": "6", "rest_seconds": 90, "tips": ["Swing arms", "Stick landing"], "is_premium": True},
        {"name": "Pallof Press", "description": "Core stability for contact", "muscle_groups": ["core", "obliques"], "difficulty": "intermediate", "sets": 3, "reps": "10 each side", "rest_seconds": 45, "tips": ["Resist rotation", "Press straight out"], "is_premium": True},
        {"name": "Lunges", "description": "Lower body strength and balance", "muscle_groups": ["quads", "glutes", "hamstrings"], "difficulty": "beginner", "sets": 3, "reps": "10 each leg", "rest_seconds": 60, "tips": ["Knee over ankle", "Control movement"], "is_premium": True},
        {"name": "Face Pulls", "description": "Shoulder health", "muscle_groups": ["rear delts", "rotator cuff"], "difficulty": "beginner", "sets": 3, "reps": "15", "rest_seconds": 45, "tips": ["Pull to face", "External rotate"], "is_premium": True},
        {"name": "Step Ups", "description": "Single leg strength", "muscle_groups": ["quads", "glutes"], "difficulty": "beginner", "sets": 3, "reps": "10 each leg", "rest_seconds": 60, "tips": ["Drive through heel", "Control descent"], "is_premium": True},
        {"name": "Cable Rows", "description": "Back strength", "muscle_groups": ["lats", "rhomboids", "biceps"], "difficulty": "beginner", "sets": 3, "reps": "12", "rest_seconds": 60, "tips": ["Pull to belly", "Squeeze back"], "is_premium": True},
        {"name": "Wall Sits", "description": "Quad endurance for defense", "muscle_groups": ["quads"], "difficulty": "beginner", "sets": 3, "reps": "60 seconds", "rest_seconds": 60, "tips": ["90 degree knees", "Back flat"], "is_premium": True},
        {"name": "Push Ups", "description": "Upper body pushing strength", "muscle_groups": ["chest", "triceps", "core"], "difficulty": "beginner", "sets": 3, "reps": "15", "rest_seconds": 60, "tips": ["Body straight", "Chest to floor"], "is_premium": True},
        {"name": "Glute Bridges", "description": "Glute activation", "muscle_groups": ["glutes", "hamstrings"], "difficulty": "beginner", "sets": 3, "reps": "15", "rest_seconds": 45, "tips": ["Squeeze at top", "Drive through heels"], "is_premium": True},
        {"name": "Plank Holds", "description": "Core endurance", "muscle_groups": ["core", "shoulders"], "difficulty": "beginner", "sets": 3, "reps": "60 seconds", "rest_seconds": 45, "tips": ["Body straight", "Engage glutes"], "is_premium": True},
        {"name": "Calf Raises", "description": "Lower leg strength", "muscle_groups": ["calves"], "difficulty": "beginner", "sets": 3, "reps": "20", "rest_seconds": 45, "tips": ["Full range", "Pause at top"], "is_premium": True},
        {"name": "Russian Twists", "description": "Core rotation", "muscle_groups": ["obliques", "core"], "difficulty": "intermediate", "sets": 3, "reps": "20 total", "rest_seconds": 45, "tips": ["Rotate fully", "Feet elevated"], "is_premium": True},
        {"name": "Lateral Lunges", "description": "Hip mobility and strength", "muscle_groups": ["quads", "glutes", "adductors"], "difficulty": "beginner", "sets": 3, "reps": "10 each side", "rest_seconds": 60, "tips": ["Push hips back", "Chest up"], "is_premium": True},
        {"name": "Mountain Climbers", "description": "Core and conditioning", "muscle_groups": ["core", "hip flexors"], "difficulty": "intermediate", "sets": 3, "reps": "30 seconds", "rest_seconds": 45, "tips": ["Hips low", "Quick feet"], "is_premium": True},
    ],
    "track": [
        {"name": "Power Cleans", "description": "Explosive hip extension for sprinting", "muscle_groups": ["back", "traps", "legs", "core"], "difficulty": "advanced", "sets": 4, "reps": "5", "rest_seconds": 120, "tips": ["Violent hip extension", "Catch in rack"], "is_premium": False},
        {"name": "Back Squats", "description": "Lower body strength for speed", "muscle_groups": ["quads", "glutes", "hamstrings"], "difficulty": "intermediate", "sets": 4, "reps": "6", "rest_seconds": 120, "tips": ["Below parallel", "Drive through heels"], "is_premium": False},
        {"name": "A-Skip Drills", "description": "Running mechanics and hip drive", "muscle_groups": ["hip flexors", "calves", "core"], "difficulty": "beginner", "sets": 4, "reps": "30 meters", "rest_seconds": 60, "tips": ["High knees", "Arm drive"], "is_premium": False},
        {"name": "Nordic Curls", "description": "Hamstring injury prevention", "muscle_groups": ["hamstrings"], "difficulty": "advanced", "sets": 3, "reps": "6", "rest_seconds": 90, "tips": ["Control descent", "Use hands to catch"], "is_premium": False},
        {"name": "Single Leg Calf Raises", "description": "Ankle power for push off", "muscle_groups": ["calves"], "difficulty": "beginner", "sets": 3, "reps": "15 each leg", "rest_seconds": 45, "tips": ["Full range", "Balance without support"], "is_premium": False},
        {"name": "Romanian Deadlifts", "description": "Hamstring and glute strength", "muscle_groups": ["hamstrings", "glutes", "lower back"], "difficulty": "intermediate", "sets": 4, "reps": "8", "rest_seconds": 90, "tips": ["Hinge at hips", "Slight knee bend"], "is_premium": True},
        {"name": "Box Jumps", "description": "Explosive power", "muscle_groups": ["quads", "glutes", "calves"], "difficulty": "intermediate", "sets": 4, "reps": "8", "rest_seconds": 90, "tips": ["Land softly", "Step down"], "is_premium": True},
        {"name": "Hip Thrusts", "description": "Glute power for sprinting", "muscle_groups": ["glutes", "hamstrings"], "difficulty": "intermediate", "sets": 4, "reps": "10", "rest_seconds": 60, "tips": ["Squeeze at top", "Drive through heels"], "is_premium": True},
        {"name": "Sled Pushes", "description": "Acceleration power", "muscle_groups": ["quads", "glutes", "calves"], "difficulty": "intermediate", "sets": 4, "reps": "30 yards", "rest_seconds": 90, "tips": ["Stay low", "Drive through toes"], "is_premium": True},
        {"name": "Single Leg RDL", "description": "Balance and hamstring strength", "muscle_groups": ["hamstrings", "glutes", "core"], "difficulty": "intermediate", "sets": 3, "reps": "10 each leg", "rest_seconds": 60, "tips": ["Flat back", "Control descent"], "is_premium": True},
        {"name": "Bulgarian Split Squats", "description": "Single leg power", "muscle_groups": ["quads", "glutes", "hamstrings"], "difficulty": "intermediate", "sets": 3, "reps": "10 each leg", "rest_seconds": 90, "tips": ["Torso upright", "Control descent"], "is_premium": True},
        {"name": "Broad Jumps", "description": "Horizontal power", "muscle_groups": ["quads", "glutes", "calves"], "difficulty": "intermediate", "sets": 4, "reps": "6", "rest_seconds": 90, "tips": ["Swing arms", "Stick landing"], "is_premium": True},
        {"name": "Core Dead Bugs", "description": "Core stability for running", "muscle_groups": ["core"], "difficulty": "beginner", "sets": 3, "reps": "10 each side", "rest_seconds": 45, "tips": ["Lower back flat", "Opposite limbs move"], "is_premium": True},
        {"name": "Hip Flexor March", "description": "Hip flexor strength", "muscle_groups": ["hip flexors", "core"], "difficulty": "intermediate", "sets": 3, "reps": "15 each leg", "rest_seconds": 45, "tips": ["Drive knee high", "Keep core tight"], "is_premium": True},
        {"name": "Seated Box Jumps", "description": "Starting power", "muscle_groups": ["quads", "glutes"], "difficulty": "advanced", "sets": 4, "reps": "6", "rest_seconds": 120, "tips": ["No momentum", "Explosive from seated"], "is_premium": True},
        {"name": "Lunges", "description": "Single leg strength", "muscle_groups": ["quads", "glutes", "hamstrings"], "difficulty": "beginner", "sets": 3, "reps": "10 each leg", "rest_seconds": 60, "tips": ["Knee over ankle", "Control movement"], "is_premium": True},
        {"name": "Pull Ups", "description": "Upper body strength", "muscle_groups": ["lats", "biceps", "core"], "difficulty": "intermediate", "sets": 3, "reps": "8", "rest_seconds": 90, "tips": ["Full hang", "Chin over bar"], "is_premium": True},
        {"name": "Pallof Press", "description": "Anti-rotation core strength", "muscle_groups": ["core", "obliques"], "difficulty": "intermediate", "sets": 3, "reps": "10 each side", "rest_seconds": 45, "tips": ["Resist rotation", "Press straight out"], "is_premium": True},
        {"name": "Bounding", "description": "Running power and coordination", "muscle_groups": ["quads", "glutes", "calves"], "difficulty": "intermediate", "sets": 4, "reps": "30 meters", "rest_seconds": 90, "tips": ["Drive knee up", "Long stride"], "is_premium": True},
        {"name": "Leg Curls", "description": "Hamstring isolation", "muscle_groups": ["hamstrings"], "difficulty": "beginner", "sets": 3, "reps": "12", "rest_seconds": 45, "tips": ["Control both phases", "No momentum"], "is_premium": True},
        {"name": "Step Ups", "description": "Single leg drive", "muscle_groups": ["quads", "glutes"], "difficulty": "beginner", "sets": 3, "reps": "10 each leg", "rest_seconds": 60, "tips": ["Drive through heel", "No push off back"], "is_premium": True},
        {"name": "Glute Bridges", "description": "Glute activation", "muscle_groups": ["glutes", "hamstrings"], "difficulty": "beginner", "sets": 3, "reps": "15", "rest_seconds": 45, "tips": ["Squeeze at top", "Drive through heels"], "is_premium": True},
        {"name": "Medicine Ball Throws", "description": "Explosive hip extension", "muscle_groups": ["core", "hips", "shoulders"], "difficulty": "intermediate", "sets": 3, "reps": "10", "rest_seconds": 60, "tips": ["Throw from hips", "Explosive release"], "is_premium": True},
        {"name": "Plank Holds", "description": "Core stability", "muscle_groups": ["core", "shoulders"], "difficulty": "beginner", "sets": 3, "reps": "45 seconds", "rest_seconds": 45, "tips": ["Body straight", "Engage glutes"], "is_premium": True},
        {"name": "Wall Drives", "description": "Acceleration mechanics", "muscle_groups": ["hip flexors", "core"], "difficulty": "intermediate", "sets": 4, "reps": "10 each leg", "rest_seconds": 60, "tips": ["Drive knee up", "Punch ground"], "is_premium": True},
        {"name": "Calf Raises", "description": "Ankle strength and power", "muscle_groups": ["calves"], "difficulty": "beginner", "sets": 3, "reps": "20", "rest_seconds": 45, "tips": ["Full range", "Pause at top"], "is_premium": True},
        {"name": "Leg Press", "description": "Quad and glute strength", "muscle_groups": ["quads", "glutes"], "difficulty": "beginner", "sets": 3, "reps": "12", "rest_seconds": 60, "tips": ["Full range", "Control the weight"], "is_premium": True},
        {"name": "Push Ups", "description": "Upper body strength", "muscle_groups": ["chest", "triceps", "core"], "difficulty": "beginner", "sets": 3, "reps": "15", "rest_seconds": 60, "tips": ["Body straight", "Chest to floor"], "is_premium": True},
        {"name": "Side Planks", "description": "Lateral core stability", "muscle_groups": ["obliques", "core"], "difficulty": "beginner", "sets": 3, "reps": "30 seconds each", "rest_seconds": 45, "tips": ["Hips up", "Body straight"], "is_premium": True},
        {"name": "Ankle Hops", "description": "Reactive ankle stiffness", "muscle_groups": ["calves", "ankles"], "difficulty": "beginner", "sets": 4, "reps": "20", "rest_seconds": 45, "tips": ["Quick contacts", "Stay on toes"], "is_premium": True},
    ]
}

# Initialize exercises in database
async def init_exercises():
    existing = await db.exercises.count_documents({})
    if existing == 0:
        exercises_to_insert = []
        for sport, exercises in EXERCISES_DB.items():
            for i, ex in enumerate(exercises):
                exercise_doc = {
                    "exercise_id": f"{sport}_{i+1}",
                    "sport": sport,
                    **ex
                }
                exercises_to_insert.append(exercise_doc)
        if exercises_to_insert:
            await db.exercises.insert_many(exercises_to_insert)
            logger.info(f"Initialized {len(exercises_to_insert)} exercises")

# ============ AUTH ROUTES ============

@api_router.post("/auth/register", response_model=TokenResponse)
async def register(user_data: UserCreate):
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user_id = f"user_{uuid.uuid4().hex[:12]}"
    hashed_pw = hash_password(user_data.password)
    
    user_doc = {
        "user_id": user_id,
        "email": user_data.email,
        "name": user_data.name,
        "password": hashed_pw,
        "profile": None,
        "is_premium": False,
        "streak": 0,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.users.insert_one(user_doc)
    token = create_token(user_id)
    
    user_response = UserResponse(
        user_id=user_id,
        email=user_data.email,
        name=user_data.name,
        profile=None,
        is_premium=False,
        streak=0,
        created_at=user_doc["created_at"]
    )
    
    return TokenResponse(access_token=token, user=user_response)

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(credentials: UserLogin):
    user = await db.users.find_one({"email": credentials.email}, {"_id": 0})
    if not user or not verify_password(credentials.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = create_token(user["user_id"])
    
    user_response = UserResponse(
        user_id=user["user_id"],
        email=user["email"],
        name=user["name"],
        profile=UserProfile(**user["profile"]) if user.get("profile") else None,
        is_premium=user.get("is_premium", False),
        streak=user.get("streak", 0),
        created_at=user["created_at"]
    )
    
    return TokenResponse(access_token=token, user=user_response)

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(user: dict = Depends(get_current_user)):
    return UserResponse(
        user_id=user["user_id"],
        email=user["email"],
        name=user["name"],
        profile=UserProfile(**user["profile"]) if user.get("profile") else None,
        is_premium=user.get("is_premium", False),
        streak=user.get("streak", 0),
        created_at=user["created_at"]
    )

# EMERGENT GOOGLE AUTH - REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
@api_router.post("/auth/google/session")
async def google_session(request: Request, response: Response):
    session_id = request.headers.get("X-Session-ID")
    if not session_id:
        raise HTTPException(status_code=400, detail="Session ID required")
    
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data",
                headers={"X-Session-ID": session_id}
            )
            if resp.status_code != 200:
                raise HTTPException(status_code=401, detail="Invalid session")
            
            data = resp.json()
            email = data.get("email")
            name = data.get("name")
            google_id = data.get("id")
            picture = data.get("picture")
            session_token = data.get("session_token")
            
            # Check if user exists
            user = await db.users.find_one({"email": email}, {"_id": 0})
            
            if not user:
                user_id = f"user_{uuid.uuid4().hex[:12]}"
                user_doc = {
                    "user_id": user_id,
                    "email": email,
                    "name": name,
                    "google_id": google_id,
                    "picture": picture,
                    "profile": None,
                    "is_premium": False,
                    "streak": 0,
                    "created_at": datetime.now(timezone.utc).isoformat()
                }
                await db.users.insert_one(user_doc)
                user = user_doc
            else:
                user_id = user["user_id"]
                # Update google info
                await db.users.update_one(
                    {"user_id": user_id},
                    {"$set": {"google_id": google_id, "picture": picture}}
                )
            
            # Store session
            await db.user_sessions.insert_one({
                "user_id": user_id,
                "session_token": session_token,
                "expires_at": datetime.now(timezone.utc) + timedelta(days=7),
                "created_at": datetime.now(timezone.utc)
            })
            
            # Create JWT token
            token = create_token(user_id)
            
            response.set_cookie(
                key="session_token",
                value=token,
                httponly=True,
                secure=True,
                samesite="none",
                path="/",
                max_age=7*24*60*60
            )
            
            return {
                "user_id": user_id,
                "email": email,
                "name": name,
                "picture": picture,
                "access_token": token
            }
    except httpx.HTTPError as e:
        logger.error(f"Google auth error: {e}")
        raise HTTPException(status_code=500, detail="Authentication failed")

@api_router.post("/auth/logout")
async def logout(response: Response, user: dict = Depends(get_current_user)):
    response.delete_cookie("session_token", path="/")
    await db.user_sessions.delete_many({"user_id": user["user_id"]})
    return {"message": "Logged out successfully"}

# ============ PROFILE ROUTES ============

@api_router.put("/profile", response_model=UserResponse)
async def update_profile(profile: UserProfile, user: dict = Depends(get_current_user)):
    await db.users.update_one(
        {"user_id": user["user_id"]},
        {"$set": {"profile": profile.model_dump()}}
    )
    
    updated_user = await db.users.find_one({"user_id": user["user_id"]}, {"_id": 0})
    return UserResponse(
        user_id=updated_user["user_id"],
        email=updated_user["email"],
        name=updated_user["name"],
        profile=UserProfile(**updated_user["profile"]) if updated_user.get("profile") else None,
        is_premium=updated_user.get("is_premium", False),
        streak=updated_user.get("streak", 0),
        created_at=updated_user["created_at"]
    )

# ============ EXERCISE ROUTES ============

@api_router.get("/exercises/{sport}")
async def get_exercises_by_sport(sport: str, user: dict = Depends(get_current_user)):
    if sport not in SPORTS:
        raise HTTPException(status_code=400, detail="Invalid sport")
    
    exercises = await db.exercises.find({"sport": sport}, {"_id": 0}).to_list(100)
    
    # If not premium, filter to only show free exercises
    if not user.get("is_premium"):
        exercises = [ex for ex in exercises if not ex.get("is_premium", False)]
    
    return exercises

@api_router.get("/exercises")
async def get_all_exercises(user: dict = Depends(get_current_user)):
    exercises = await db.exercises.find({}, {"_id": 0}).to_list(200)
    
    if not user.get("is_premium"):
        exercises = [ex for ex in exercises if not ex.get("is_premium", False)]
    
    return exercises

@api_router.get("/sports")
async def get_sports():
    return {
        "sports": [
            {"id": "baseball", "name": "Baseball", "icon": "⚾", "description": "Power hitting and explosive throwing"},
            {"id": "hockey", "name": "Hockey", "icon": "🏒", "description": "Skating power and stick handling"},
            {"id": "soccer", "name": "Soccer", "icon": "⚽", "description": "Endurance and kicking power"},
            {"id": "football", "name": "Football", "icon": "🏈", "description": "Explosive power and tackling strength"},
            {"id": "basketball", "name": "Basketball", "icon": "🏀", "description": "Vertical jump and court speed"},
            {"id": "track", "name": "Track & Field", "icon": "🏃", "description": "Sprint speed and explosive starts"}
        ]
    }

# ============ WORKOUT PLAN ROUTES ============

def generate_workout_for_user(user: dict, sport: str, date: str) -> Dict[str, Any]:
    """Generate a personalized workout based on user profile"""
    profile = user.get("profile") or {}
    age = profile.get("age", 18)
    skill_level = profile.get("skill_level", "intermediate")
    is_premium = user.get("is_premium", False)
    
    # Get exercises for the sport
    sport_exercises = EXERCISES_DB.get(sport, [])
    
    # Filter based on premium status
    if not is_premium:
        available = [ex for ex in sport_exercises if not ex.get("is_premium", False)]
    else:
        available = sport_exercises
    
    # Adjust difficulty based on age and skill
    if age < 16 or skill_level == "beginner":
        available = [ex for ex in available if ex.get("difficulty") in ["beginner", "intermediate"]]
    elif skill_level == "advanced":
        pass  # Use all difficulties
    
    # Select exercises for the day (5-8 exercises)
    import random
    num_exercises = 5 if not is_premium else random.randint(6, 8)
    selected = random.sample(available, min(num_exercises, len(available)))
    
    # Adjust reps based on age
    workout_exercises = []
    for ex in selected:
        ex_copy = ex.copy()
        if age < 16:
            # Reduce volume for younger athletes
            if isinstance(ex_copy.get("sets"), int):
                ex_copy["sets"] = max(2, ex_copy["sets"] - 1)
        workout_exercises.append(ex_copy)
    
    return {
        "plan_id": f"plan_{uuid.uuid4().hex[:12]}",
        "user_id": user["user_id"],
        "date": date,
        "sport": sport,
        "exercises": workout_exercises,
        "completed": False,
        "estimated_duration": len(workout_exercises) * 8  # ~8 min per exercise
    }

@api_router.get("/workout/today")
async def get_today_workout(user: dict = Depends(get_current_user)):
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    
    # Check if user has a profile with sport
    profile = user.get("profile")
    if not profile or not profile.get("sport"):
        return {"has_workout": False, "message": "Please complete your profile and select a sport"}
    
    # Check for existing workout
    existing = await db.workout_plans.find_one(
        {"user_id": user["user_id"], "date": today},
        {"_id": 0}
    )
    
    if existing:
        return {"has_workout": True, "workout": existing}
    
    # Generate new workout (only for premium users)
    if not user.get("is_premium"):
        return {"has_workout": False, "message": "Upgrade to premium for daily workout plans"}
    
    sport = profile.get("sport")
    workout = generate_workout_for_user(user, sport, today)
    
    await db.workout_plans.insert_one(workout)
    
    return {"has_workout": True, "workout": workout}

@api_router.post("/workout/generate")
async def generate_workout(sport: str, user: dict = Depends(get_current_user)):
    if sport not in SPORTS:
        raise HTTPException(status_code=400, detail="Invalid sport")
    
    if not user.get("is_premium"):
        raise HTTPException(status_code=403, detail="Premium required for workout generation")
    
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    
    # Delete existing workout for today
    await db.workout_plans.delete_many({"user_id": user["user_id"], "date": today})
    
    workout = generate_workout_for_user(user, sport, today)
    await db.workout_plans.insert_one(workout)
    
    return workout

@api_router.post("/workout/{plan_id}/complete")
async def complete_workout(plan_id: str, user: dict = Depends(get_current_user)):
    workout = await db.workout_plans.find_one(
        {"plan_id": plan_id, "user_id": user["user_id"]},
        {"_id": 0}
    )
    
    if not workout:
        raise HTTPException(status_code=404, detail="Workout not found")
    
    await db.workout_plans.update_one(
        {"plan_id": plan_id},
        {"$set": {"completed": True}}
    )
    
    # Update streak
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    yesterday = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")
    
    # Check if completed yesterday
    yesterday_workout = await db.workout_plans.find_one(
        {"user_id": user["user_id"], "date": yesterday, "completed": True}
    )
    
    current_streak = user.get("streak", 0)
    if yesterday_workout:
        new_streak = current_streak + 1
    else:
        new_streak = 1
    
    await db.users.update_one(
        {"user_id": user["user_id"]},
        {"$set": {"streak": new_streak}}
    )
    
    # Log progress
    await db.progress.insert_one({
        "entry_id": f"progress_{uuid.uuid4().hex[:12]}",
        "user_id": user["user_id"],
        "date": today,
        "exercises_completed": len(workout["exercises"]),
        "workout_completed": True,
        "streak": new_streak
    })
    
    return {"message": "Workout completed!", "new_streak": new_streak}

@api_router.get("/workout/calendar")
async def get_workout_calendar(month: int, year: int, user: dict = Depends(get_current_user)):
    """Get workout history for a specific month"""
    start_date = f"{year}-{month:02d}-01"
    if month == 12:
        end_date = f"{year+1}-01-01"
    else:
        end_date = f"{year}-{month+1:02d}-01"
    
    workouts = await db.workout_plans.find(
        {
            "user_id": user["user_id"],
            "date": {"$gte": start_date, "$lt": end_date}
        },
        {"_id": 0, "date": 1, "completed": 1, "sport": 1}
    ).to_list(50)
    
    return {"workouts": workouts}

# ============ PROGRESS ROUTES ============

@api_router.get("/progress/stats")
async def get_progress_stats(user: dict = Depends(get_current_user)):
    # Get last 30 days of progress
    thirty_days_ago = (datetime.now(timezone.utc) - timedelta(days=30)).strftime("%Y-%m-%d")
    
    progress = await db.progress.find(
        {"user_id": user["user_id"], "date": {"$gte": thirty_days_ago}},
        {"_id": 0}
    ).to_list(100)
    
    total_workouts = len([p for p in progress if p.get("workout_completed")])
    total_exercises = sum(p.get("exercises_completed", 0) for p in progress)
    
    return {
        "streak": user.get("streak", 0),
        "workouts_this_month": total_workouts,
        "exercises_completed": total_exercises,
        "daily_progress": progress
    }

# ============ JARVIS AI ROUTES ============

JARVIS_SYSTEM_PROMPT = """You are Jarvis, an AI fitness coach assistant for FitAcademy, a workout app for high school and college athletes. You specialize in:

1. Exercise guidance and proper form
2. Sport-specific training advice (baseball, hockey, soccer, football, basketball, track)
3. Nutrition recommendations for young athletes
4. Injury prevention and recovery tips
5. Workout motivation and mental performance

Be energetic, supportive, and knowledgeable. Keep responses concise but helpful. Use athletic terminology but explain when needed. Always prioritize safety and proper form.

If asked about something outside your expertise, politely redirect to fitness and athletic performance topics.

Remember: You're talking to young athletes aged 14-24. Be encouraging and positive!"""

@api_router.post("/jarvis/chat", response_model=ChatResponse)
async def chat_with_jarvis(message: ChatMessage, user: dict = Depends(get_current_user)):
    # Get user's sport for context
    profile = user.get("profile") or {}
    sport = profile.get("sport", "general") if profile else "general"
    age = profile.get("age", 'unknown') if profile else 'unknown'
    
    # Build context-aware responses based on user's question
    user_msg = message.message.lower()
    
    # Smart fallback responses based on sport and question type
    if not EMERGENT_LLM_KEY:
        return generate_smart_response(user_msg, sport, age, user.get("name", "Athlete"))
    
    try:
        # Try Emergent API endpoint
        async with httpx.AsyncClient(timeout=30.0) as http_client:
            response = await http_client.post(
                "https://api.emergentintegrations.ai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {EMERGENT_LLM_KEY}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "gpt-5.2",
                    "messages": [
                        {"role": "system", "content": JARVIS_SYSTEM_PROMPT},
                        {"role": "system", "content": f"User's sport: {sport}. Age: {age}."},
                        {"role": "user", "content": message.message}
                    ],
                    "max_tokens": 500,
                    "temperature": 0.7
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                ai_response = data["choices"][0]["message"]["content"]
            else:
                # Fallback to smart responses
                return generate_smart_response(user_msg, sport, age, user.get("name", "Athlete"))
        
        # Generate follow-up suggestions
        suggestions = get_suggestions(user_msg)
        
        # Save chat history
        await db.chat_history.insert_one({
            "user_id": user["user_id"],
            "message": message.message,
            "response": ai_response,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        
        return ChatResponse(response=ai_response, suggestions=suggestions)
        
    except Exception as e:
        logger.error(f"Jarvis AI error: {e}")
        return generate_smart_response(user_msg, sport, age, user.get("name", "Athlete"))


def get_suggestions(user_msg: str) -> List[str]:
    """Generate contextual suggestions based on user message"""
    if "exercise" in user_msg or "workout" in user_msg:
        return ["How do I improve my form?", "What are alternative exercises?", "How many sets should I do?"]
    elif "nutrition" in user_msg or "eat" in user_msg or "food" in user_msg:
        return ["What should I eat before a game?", "Best post-workout meals?", "How much protein do I need?"]
    elif "injury" in user_msg or "pain" in user_msg or "sore" in user_msg:
        return ["Should I see a doctor?", "How long should I rest?", "What stretches help?"]
    elif "warm" in user_msg or "stretch" in user_msg:
        return ["Dynamic vs static stretching?", "How long to warm up?", "Pre-game routine tips?"]
    else:
        return ["Tell me about my sport", "Suggest a workout", "Nutrition tips"]


def generate_smart_response(user_msg: str, sport: str, age, name: str) -> ChatResponse:
    """Generate intelligent responses based on user question type"""
    
    sport_exercises = {
        "baseball": "For baseball, focus on rotational power exercises like medicine ball throws, hip rotation drills, and wrist strengthening. Your core and shoulders are crucial for batting and throwing power!",
        "hockey": "Hockey demands strong legs and quick lateral movement. Try lateral bounds, goblet squats, and Copenhagen planks for groin strength. Skating power comes from your glutes and quads!",
        "soccer": "Soccer players need endurance and explosive power. Bulgarian split squats, box jumps, and Nordic curls are essential. Don't forget hip mobility for those kicks!",
        "football": "Football requires explosive strength. Power cleans, squats, and bench press build the power you need. Combine with agility drills for complete performance!",
        "basketball": "For basketball, depth jumps and lateral bounds improve your vertical and court speed. Focus on single-leg exercises for balance and stability during games!",
        "track": "Track athletes benefit from power cleans, A-skips, and hip thrusts for explosive starts. Don't neglect your core - it's essential for maintaining form!"
    }
    
    nutrition_tips = {
        "baseball": "Eat complex carbs 3-4 hours before games for sustained energy. Lean proteins help recover those throwing muscles. Stay hydrated - dehydration kills bat speed!",
        "hockey": "Hockey burns massive calories! Load up on carbs before games, protein after. Keep electrolytes up during those intense shifts. Hydrate constantly!",
        "soccer": "Running 7+ miles per game requires serious fuel! Pasta and rice before games, chocolate milk after for recovery. Bananas are your best friend for cramps!",
        "football": "Protein is king for football - aim for 1g per pound of body weight. Carbs fuel those explosive plays. Time your meals 3 hours before practice!",
        "basketball": "Light, easily digestible foods before games - avoid heavy meals. Post-game protein shakes work great. Hydration affects your shot more than you think!",
        "track": "Timing matters for track! Light carbs 2 hours before, nothing heavy. Iron-rich foods help endurance. Recovery nutrition within 30 minutes is crucial!"
    }
    
    injury_prevention = {
        "baseball": "Shoulder and elbow health is crucial! Always warm up your arm progressively, never skip stretching, and strengthen your rotator cuff. Ice after throwing!",
        "hockey": "Groin injuries are common - stretch daily and strengthen your adductors. Proper hip mobility prevents back issues. Neck strengthening protects against collisions!",
        "soccer": "ACL prevention is key - strengthen hamstrings and work on landing mechanics. Dynamic warm-ups before games, static stretching after. Don't ignore ankle mobility!",
        "football": "Neck rolls, hip flexor stretches, and proper tackling form prevent most injuries. Build a strong core to protect your spine. Never skip the warm-up!",
        "basketball": "Ankle sprains and knee injuries are preventable! Balance training, proper jumping mechanics, and ankle strengthening are your best protection. Stretch those hip flexors!",
        "track": "Hamstring pulls are the enemy - never skip warm-ups! Strengthen your hip flexors, maintain good running form, and increase mileage gradually. Rest days matter!"
    }
    
    warmup_routines = {
        "general": "Start with 5 minutes of light jogging, then dynamic stretches: leg swings, arm circles, high knees, and butt kicks. Add sport-specific movements for 5 more minutes. Total: 10-15 minutes before activity!"
    }
    
    # Determine response based on question type
    sport_key = sport if sport in sport_exercises else "general"
    
    if "warm" in user_msg or "stretch" in user_msg:
        response = warmup_routines["general"]
        if sport_key != "general":
            response += f"\n\nFor {sport}, add sport-specific movements like " + {
                "baseball": "arm circles, trunk rotations, and light throwing.",
                "hockey": "lateral shuffles, hip circles, and stick handling.",
                "soccer": "dynamic leg swings, ball touches, and passing drills.",
                "football": "high knees, backpedals, and position-specific drills.",
                "basketball": "layup lines, jump shots, and defensive slides.",
                "track": "A-skips, B-skips, and acceleration buildups."
            }.get(sport_key, "sport-specific movement patterns.")
    
    elif "nutrition" in user_msg or "eat" in user_msg or "food" in user_msg or "diet" in user_msg:
        response = nutrition_tips.get(sport_key, "Focus on balanced meals with lean protein, complex carbs, and plenty of vegetables. Stay hydrated and time your meals around training!")
    
    elif "injury" in user_msg or "pain" in user_msg or "sore" in user_msg or "hurt" in user_msg:
        response = injury_prevention.get(sport_key, "Listen to your body! Rest when needed, ice for acute pain, and see a doctor if pain persists more than a few days. Prevention is key - always warm up properly!")
    
    elif "exercise" in user_msg or "workout" in user_msg or "train" in user_msg:
        response = sport_exercises.get(sport_key, "Focus on compound movements like squats, deadlifts, and presses. Add sport-specific exercises and don't forget your core and flexibility work!")
    
    elif "hello" in user_msg or "hi" in user_msg or "hey" in user_msg:
        response = f"Hey {name}! 💪 I'm Jarvis, your AI fitness coach. I'm here to help with your {sport if sport != 'general' else 'athletic'} training - exercises, nutrition, injury prevention, and more. What can I help you with today?"
    
    elif "who are you" in user_msg or "what can you do" in user_msg:
        response = f"I'm Jarvis, your personal AI fitness coach! I specialize in helping athletes like you with sport-specific training advice, nutrition guidance, injury prevention tips, and workout recommendations. I'm tailored for {sport if sport != 'general' else 'your sport'} - ask me anything about training!"
    
    else:
        response = f"Great question! As your {sport if sport != 'general' else 'athletic'} coach, I can help with:\n\n" \
                   f"🏋️ Sport-specific exercises and workouts\n" \
                   f"🥗 Nutrition and meal timing\n" \
                   f"🩹 Injury prevention and recovery\n" \
                   f"🔥 Warm-up and stretching routines\n\n" \
                   f"Try asking something like 'What exercises should I do?' or 'What should I eat before a game?'"
    
    suggestions = get_suggestions(user_msg)
    
    return ChatResponse(response=response, suggestions=suggestions)

@api_router.get("/jarvis/history")
async def get_chat_history(limit: int = 20, user: dict = Depends(get_current_user)):
    history = await db.chat_history.find(
        {"user_id": user["user_id"]},
        {"_id": 0}
    ).sort("timestamp", -1).limit(limit).to_list(limit)
    
    return {"history": list(reversed(history))}

# ============ SUBSCRIPTION ROUTES ============

SUBSCRIPTION_PRICE = 15.00  # $15/month

@api_router.post("/subscription/checkout")
async def create_checkout(request: SubscriptionRequest, user: dict = Depends(get_current_user)):
    if not STRIPE_API_KEY:
        raise HTTPException(status_code=500, detail="Payment service not configured")
    
    # Dynamic import for stripe integration
    try:
        from emergentintegrations.payments.stripe.checkout import StripeCheckout, CheckoutSessionRequest
        
        origin_url = request.origin_url
        success_url = f"{origin_url}/subscription/success?session_id={{CHECKOUT_SESSION_ID}}"
        cancel_url = f"{origin_url}/subscription"
        
        webhook_url = f"{origin_url}/api/webhook/stripe"
        stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
        
        checkout_request = CheckoutSessionRequest(
            amount=SUBSCRIPTION_PRICE,
            currency="usd",
            success_url=success_url,
            cancel_url=cancel_url,
            metadata={
                "user_id": user["user_id"],
                "subscription_type": "premium"
            }
        )
        
        session = await stripe_checkout.create_checkout_session(checkout_request)
        
        # Create payment transaction record
        await db.payment_transactions.insert_one({
            "transaction_id": f"txn_{uuid.uuid4().hex[:12]}",
            "user_id": user["user_id"],
            "session_id": session.session_id,
            "amount": SUBSCRIPTION_PRICE,
            "currency": "usd",
            "payment_status": "pending",
            "created_at": datetime.now(timezone.utc).isoformat()
        })
        
        return {"checkout_url": session.url, "session_id": session.session_id}
        
    except ImportError:
        # Fallback mock for testing
        session_id = f"cs_test_{uuid.uuid4().hex}"
        await db.payment_transactions.insert_one({
            "transaction_id": f"txn_{uuid.uuid4().hex[:12]}",
            "user_id": user["user_id"],
            "session_id": session_id,
            "amount": SUBSCRIPTION_PRICE,
            "currency": "usd",
            "payment_status": "pending",
            "created_at": datetime.now(timezone.utc).isoformat()
        })
        return {
            "checkout_url": f"{request.origin_url}/subscription/success?session_id={session_id}",
            "session_id": session_id,
            "mock": True
        }

@api_router.get("/subscription/status/{session_id}")
async def check_subscription_status(session_id: str, user: dict = Depends(get_current_user)):
    transaction = await db.payment_transactions.find_one(
        {"session_id": session_id, "user_id": user["user_id"]},
        {"_id": 0}
    )
    
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    
    try:
        from emergentintegrations.payments.stripe.checkout import StripeCheckout
        
        stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url="")
        status = await stripe_checkout.get_checkout_status(session_id)
        
        if status.payment_status == "paid":
            # Update user to premium
            await db.users.update_one(
                {"user_id": user["user_id"]},
                {"$set": {"is_premium": True, "premium_since": datetime.now(timezone.utc).isoformat()}}
            )
            
            # Update transaction
            await db.payment_transactions.update_one(
                {"session_id": session_id},
                {"$set": {"payment_status": "paid"}}
            )
        
        return {
            "status": status.status,
            "payment_status": status.payment_status,
            "is_premium": status.payment_status == "paid"
        }
        
    except ImportError:
        # Mock for testing - automatically upgrade
        await db.users.update_one(
            {"user_id": user["user_id"]},
            {"$set": {"is_premium": True, "premium_since": datetime.now(timezone.utc).isoformat()}}
        )
        await db.payment_transactions.update_one(
            {"session_id": session_id},
            {"$set": {"payment_status": "paid"}}
        )
        return {"status": "complete", "payment_status": "paid", "is_premium": True, "mock": True}

@api_router.post("/webhook/stripe")
async def stripe_webhook(request: Request):
    try:
        body = await request.body()
        signature = request.headers.get("Stripe-Signature")
        
        from emergentintegrations.payments.stripe.checkout import StripeCheckout
        stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url="")
        
        event = await stripe_checkout.handle_webhook(body, signature)
        
        if event.event_type == "PAYMENT.CAPTURE.COMPLETED":
            # Update user to premium based on metadata
            if event.metadata and event.metadata.get("user_id"):
                await db.users.update_one(
                    {"user_id": event.metadata["user_id"]},
                    {"$set": {"is_premium": True}}
                )
        
        return {"status": "processed"}
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return {"status": "error"}

# ============ MAIN APP SETUP ============

# Include router
app.include_router(api_router)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup():
    await init_exercises()
    logger.info("FitAcademy API started!")

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
