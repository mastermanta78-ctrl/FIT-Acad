#!/usr/bin/env python3

import requests
import sys
import json
from datetime import datetime
import uuid

class FitAcademyAPITester:
    def __init__(self, base_url="https://fitacademy-3.preview.emergentagent.com"):
        self.base_url = base_url
        self.token = None
        self.user_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name}")
        else:
            print(f"❌ {name} - {details}")
        
        self.test_results.append({
            "test": name,
            "success": success,
            "details": details,
            "timestamp": datetime.now().isoformat()
        })

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.base_url}/api/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        
        if self.token:
            test_headers['Authorization'] = f'Bearer {self.token}'
        
        if headers:
            test_headers.update(headers)

        try:
            if method == 'GET':
                response = requests.get(url, headers=test_headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=test_headers, timeout=10)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=test_headers, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, headers=test_headers, timeout=10)

            success = response.status_code == expected_status
            details = f"Status: {response.status_code}"
            
            if not success:
                details += f" (expected {expected_status})"
                try:
                    error_data = response.json()
                    details += f" - {error_data.get('detail', 'Unknown error')}"
                except:
                    details += f" - {response.text[:100]}"
            
            self.log_test(name, success, details)
            
            if success:
                try:
                    return True, response.json()
                except:
                    return True, {}
            else:
                return False, {}

        except requests.exceptions.RequestException as e:
            self.log_test(name, False, f"Request failed: {str(e)}")
            return False, {}

    def test_sports_endpoint(self):
        """Test sports endpoint"""
        success, response = self.run_test(
            "Get Sports List",
            "GET",
            "sports",
            200
        )
        
        if success and 'sports' in response:
            sports = response['sports']
            expected_sports = ['baseball', 'hockey', 'soccer', 'football', 'basketball', 'track']
            found_sports = [sport['id'] for sport in sports]
            
            if all(sport in found_sports for sport in expected_sports):
                self.log_test("All 6 sports present", True)
            else:
                missing = [s for s in expected_sports if s not in found_sports]
                self.log_test("All 6 sports present", False, f"Missing: {missing}")
        
        return success

    def test_user_registration(self):
        """Test user registration"""
        test_email = f"test_{uuid.uuid4().hex[:8]}@example.com"
        test_name = "Test User"
        test_password = "TestPass123!"
        
        success, response = self.run_test(
            "User Registration",
            "POST",
            "auth/register",
            200,
            data={
                "email": test_email,
                "name": test_name,
                "password": test_password
            }
        )
        
        if success and 'access_token' in response:
            self.token = response['access_token']
            self.user_id = response['user']['user_id']
            self.test_email = test_email
            self.test_password = test_password
            self.log_test("Registration returns token", True)
        else:
            self.log_test("Registration returns token", False, "No access_token in response")
        
        return success

    def test_user_login(self):
        """Test user login"""
        if not hasattr(self, 'test_email'):
            self.log_test("User Login", False, "No test user created")
            return False
            
        success, response = self.run_test(
            "User Login",
            "POST",
            "auth/login",
            200,
            data={
                "email": self.test_email,
                "password": self.test_password
            }
        )
        
        if success and 'access_token' in response:
            self.token = response['access_token']
            self.log_test("Login returns token", True)
        else:
            self.log_test("Login returns token", False, "No access_token in response")
        
        return success

    def test_auth_me(self):
        """Test getting current user info"""
        if not self.token:
            self.log_test("Get Current User", False, "No auth token")
            return False
            
        success, response = self.run_test(
            "Get Current User",
            "GET",
            "auth/me",
            200
        )
        
        if success and 'user_id' in response:
            self.log_test("User data returned", True)
        else:
            self.log_test("User data returned", False, "No user_id in response")
        
        return success

    def test_profile_update(self):
        """Test profile update"""
        if not self.token:
            self.log_test("Update Profile", False, "No auth token")
            return False
            
        profile_data = {
            "age": 18,
            "height": 72.0,
            "weight": 180.0,
            "sport": "baseball",
            "skill_level": "intermediate"
        }
        
        success, response = self.run_test(
            "Update Profile",
            "PUT",
            "profile",
            200,
            data=profile_data
        )
        
        if success and response.get('profile'):
            profile = response['profile']
            if profile.get('sport') == 'baseball' and profile.get('age') == 18:
                self.log_test("Profile data saved correctly", True)
            else:
                self.log_test("Profile data saved correctly", False, "Profile data mismatch")
        else:
            self.log_test("Profile data saved correctly", False, "No profile in response")
        
        return success

    def test_exercises_by_sport(self):
        """Test getting exercises by sport"""
        if not self.token:
            self.log_test("Get Exercises by Sport", False, "No auth token")
            return False
            
        success, response = self.run_test(
            "Get Baseball Exercises",
            "GET",
            "exercises/baseball",
            200
        )
        
        if success and isinstance(response, list):
            if len(response) >= 5:  # Free users should get 5 exercises
                self.log_test("Baseball exercises returned", True, f"Got {len(response)} exercises")
                
                # Check exercise structure
                if response and all(key in response[0] for key in ['exercise_id', 'name', 'sport', 'description']):
                    self.log_test("Exercise structure valid", True)
                else:
                    self.log_test("Exercise structure valid", False, "Missing required fields")
            else:
                self.log_test("Baseball exercises returned", False, f"Only got {len(response)} exercises")
        else:
            self.log_test("Baseball exercises returned", False, "Response not a list")
        
        return success

    def test_all_exercises(self):
        """Test getting all exercises"""
        if not self.token:
            self.log_test("Get All Exercises", False, "No auth token")
            return False
            
        success, response = self.run_test(
            "Get All Exercises",
            "GET",
            "exercises",
            200
        )
        
        if success and isinstance(response, list):
            sports_found = set()
            for exercise in response:
                if 'sport' in exercise:
                    sports_found.add(exercise['sport'])
            
            if len(sports_found) >= 6:  # Should have exercises from all 6 sports
                self.log_test("Exercises from all sports", True, f"Found {len(sports_found)} sports")
            else:
                self.log_test("Exercises from all sports", False, f"Only {len(sports_found)} sports found")
        else:
            self.log_test("All exercises returned", False, "Response not a list")
        
        return success

    def test_jarvis_chat(self):
        """Test Jarvis AI chat"""
        if not self.token:
            self.log_test("Jarvis Chat", False, "No auth token")
            return False
            
        success, response = self.run_test(
            "Jarvis Chat",
            "POST",
            "jarvis/chat",
            200,
            data={"message": "What's the best warm-up routine?"}
        )
        
        if success and 'response' in response:
            if len(response['response']) > 10:  # Should get a meaningful response
                self.log_test("Jarvis responds with content", True)
            else:
                self.log_test("Jarvis responds with content", False, "Response too short")
        else:
            self.log_test("Jarvis responds with content", False, "No response field")
        
        return success

    def test_workout_today(self):
        """Test today's workout endpoint"""
        if not self.token:
            self.log_test("Today's Workout", False, "No auth token")
            return False
            
        success, response = self.run_test(
            "Get Today's Workout",
            "GET",
            "workout/today",
            200
        )
        
        if success:
            # For free users, should indicate no workout or premium required
            if 'has_workout' in response:
                self.log_test("Workout endpoint responds", True)
            else:
                self.log_test("Workout endpoint responds", False, "No has_workout field")
        
        return success

    def test_progress_stats(self):
        """Test progress stats endpoint"""
        if not self.token:
            self.log_test("Progress Stats", False, "No auth token")
            return False
            
        success, response = self.run_test(
            "Get Progress Stats",
            "GET",
            "progress/stats",
            200
        )
        
        if success and isinstance(response, dict):
            self.log_test("Progress stats returned", True)
        else:
            self.log_test("Progress stats returned", False, "Invalid response format")
        
        return success

    def test_subscription_create(self):
        """Test subscription creation endpoint"""
        if not self.token:
            self.log_test("Create Subscription", False, "No auth token")
            return False
            
        success, response = self.run_test(
            "Create Subscription",
            "POST",
            "subscription/create",
            200,
            data={"origin_url": "https://example.com"}
        )
        
        if success and 'checkout_url' in response:
            self.log_test("Subscription checkout URL returned", True)
        else:
            self.log_test("Subscription checkout URL returned", False, "No checkout_url in response")
        
        return success

    def run_all_tests(self):
        """Run all tests in sequence"""
        print("🚀 Starting FitAcademy API Tests...")
        print(f"Testing against: {self.base_url}")
        print("=" * 50)
        
        # Test public endpoints first
        self.test_sports_endpoint()
        
        # Test authentication flow
        if self.test_user_registration():
            self.test_auth_me()
            self.test_profile_update()
            
            # Test authenticated endpoints
            self.test_exercises_by_sport()
            self.test_all_exercises()
            self.test_jarvis_chat()
            self.test_workout_today()
            self.test_progress_stats()
            self.test_subscription_create()
            
            # Test login with existing user
            self.test_user_login()
        
        print("=" * 50)
        print(f"📊 Tests completed: {self.tests_passed}/{self.tests_run} passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return 0
        else:
            print(f"❌ {self.tests_run - self.tests_passed} tests failed")
            return 1

    def get_summary(self):
        """Get test summary"""
        return {
            "total_tests": self.tests_run,
            "passed_tests": self.tests_passed,
            "failed_tests": self.tests_run - self.tests_passed,
            "success_rate": (self.tests_passed / self.tests_run * 100) if self.tests_run > 0 else 0,
            "test_results": self.test_results
        }

def main():
    tester = FitAcademyAPITester()
    exit_code = tester.run_all_tests()
    
    # Save detailed results
    summary = tester.get_summary()
    with open('/app/test_reports/backend_test_results.json', 'w') as f:
        json.dump(summary, f, indent=2)
    
    return exit_code

if __name__ == "__main__":
    sys.exit(main())