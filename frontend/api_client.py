"""
API Client for QuizArena Backend
Handles all HTTP requests from Streamlit frontend to Flask backend
"""

import requests
import os
from typing import Optional, Dict, Any, Tuple

# Backend API base URL
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")


class APIClient:
    """Client for interacting with QuizArena backend API"""
    
    def __init__(self, base_url: str = API_BASE_URL):
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.token = None
        # Build a list of candidate base URLs to try when DNS/host resolution fails.
        # This helps when the frontend is run on the host (localhost) but was
        # previously configured to call the Docker service hostname like "backend".
        env_base = os.getenv("API_BASE_URL")
        candidates = [self.base_url]
        if env_base and env_base not in candidates:
            candidates.append(env_base.rstrip("/"))
        # Common container/host aliases
        for alt in [
            "http://backend:8000",
            "http://host.docker.internal:8000",
            "http://127.0.0.1:8000",
            "http://localhost:8000",
        ]:
            if alt not in candidates:
                candidates.append(alt)
        self._candidates = candidates
    
    def set_token(self, token: str):
        """Set authentication token"""
        self.token = token
        self.session.headers.update({"Authorization": f"Bearer {token}"})
    
    def clear_token(self):
        """Clear authentication token"""
        self.token = None
        if "Authorization" in self.session.headers:
            del self.session.headers["Authorization"]
    
    # ================== Authentication ==================
    
    def signup(self, first_name: str, last_name: str, username: str, 
               email: str, password: str, dob: str = None, 
               institution: str = None) -> Dict[str, Any]:
        """
        Create a new user account
        
        Returns:
            dict: Response with 'success', 'token', and 'user' fields
        """
        url = f"{self.base_url}/auth/signup"
        data = {
            "first_name": first_name,
            "last_name": last_name,
            "username": username,
            "email": email,
            "password": password,
            "dob": dob,
            "institution": institution
        }
        
        try:
            response = self.session.post(url, json=data)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.ConnectionError:
            return {"error": f"⚠️ Cannot connect to backend at {self.base_url}. Make sure the backend is running (python app.py)."}
        except requests.exceptions.Timeout:
            return {"error": "⏱️ Request timed out. Backend is not responding."}
        except requests.exceptions.RequestException as e:
            if hasattr(e, 'response') and e.response is not None:
                try:
                    return e.response.json()
                except:
                    return {"error": f"Server error: {e.response.status_code} - {e.response.text[:100]}"}
            return {"error": str(e)}
    
    def login(self, email_or_username: str, password: str) -> Dict[str, Any]:
        """
        Login with email and password
        
        Returns:
            dict: Response with 'success', 'token', and 'user' fields
        """
        url = f"{self.base_url}/auth/login"
        data = {
            "email": email_or_username,
            "password": password
        }
        
        try:
            response = self.session.post(url, json=data)
            response.raise_for_status()
            result = response.json()
            
            # Auto-set token if login successful
            if result.get("success") and result.get("token"):
                self.set_token(result["token"])
            
            return result
        except requests.exceptions.ConnectionError:
            return {"error": f"⚠️ Cannot connect to backend at {self.base_url}. Make sure the backend is running (python app.py)."}
        except requests.exceptions.Timeout:
            return {"error": "⏱️ Request timed out. Backend is not responding."}
        except requests.exceptions.RequestException as e:
            if hasattr(e, 'response') and e.response is not None:
                try:
                    return e.response.json()
                except:
                    return {"error": f"Server error: {e.response.status_code}"}
            return {"error": str(e)}
        
    def direct_reset_password(self, email: str, new_password: str) -> Dict[str, Any]:
        """
        Directly resets the password using the email/username and new password.
        Used for the simplified development-only workflow.
        
        Args:
            email_or_username (str): The user's email or username.
            new_password (str): The new password to set.
            
        Returns:
            dict: Response with 'success' and 'message' fields.
        """
        # Note: We still hit the same endpoint, but with the necessary data.
        url = f"{self.base_url}/auth/reset-password"
        
        # The backend expects 'email' or 'username' and 'new_password'
        data = {
            "email": email, 
            "new_password": new_password
        }
        
        try:
            response = self.session.post(url, json=data)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.ConnectionError:
            return {"error": f"⚠️ Cannot connect to backend at {self.base_url}. Make sure the backend is running."}
        except requests.exceptions.RequestException as e:
            if hasattr(e, 'response') and e.response is not None:
                try:
                    # Return error from backend if available
                    return e.response.json()
                except:
                    # Return generic status code error
                    return {"error": f"Server error: {e.response.status_code}"}
            return {"error": str(e)}

    
    def reset_password(self, email: str) -> Dict[str, Any]:
        """
        Request password reset
        
        Returns:
            dict: Response with 'success' and 'message' fields
        """
        url = f"{self.base_url}/auth/reset-password"
        data = {"email": email}
        
        try:
            response = self.session.post(url, json=data)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.ConnectionError:
            return {"error": f"⚠️ Cannot connect to backend at {self.base_url}. Make sure the backend is running (python app.py)."}
        except requests.exceptions.Timeout:
            return {"error": "⏱️ Request timed out. Backend is not responding."}
        except requests.exceptions.RequestException as e:
            if hasattr(e, 'response') and e.response is not None:
                try:
                    return e.response.json()
                except:
                    return {"error": f"Server error: {e.response.status_code}"}
            return {"error": str(e)}
    
    # ================== User Profile ==================
    
    def get_current_user(self) -> Optional[Dict[str, Any]]:
        """
        Get current user profile
        
        Returns:
            dict: User profile data or None if not authenticated
        """
        if not self.token:
            return None
        
        url = f"{self.base_url}/api/users/me"
        
        try:
            response = self.session.get(url)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException:
            return None
    
    # ================== Questions ==================
    
    def get_questions(self, course: str = None, q_type: str = None, 
                     difficulty: str = None, tags: str = None, 
                     search: str = None, page: int = 1, size: int = 50) -> Dict[str, Any]:
        """
        Get questions list with filters
        
        Returns:
            dict: {'items': [...], 'total': int, 'page': int, 'size': int, 'pages': int}
        """
        url = f"{self.base_url}/api/questions"
        params = {
            "page": page,
            "size": size
        }
        
        if course:
            params["course"] = course
        if q_type:
            params["q_type"] = q_type
        if difficulty:
            params["difficulty"] = difficulty
        if tags:
            params["tags"] = tags
        if search:
            params["search"] = search
        
        try:
            response = self.session.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {"items": [], "total": 0, "page": page, "size": size, "pages": 0, "error": str(e)}
    
    def get_question(self, question_id: str) -> Dict[str, Any]:
        """Get a single question by ID"""
        url = f"{self.base_url}/api/questions/{question_id}"
        
        try:
            response = self.session.get(url)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            if hasattr(e, 'response') and e.response is not None:
                try:
                    return e.response.json()
                except:
                    return {"error": f"Server error: {e.response.status_code}"}
            return {"error": str(e)}
    
    # ================== Cart ==================
    
    def get_cart(self) -> Dict[str, Any]:
        """
        Get current user's cart items
        
        Returns:
            dict: {'items': [...], 'count': int}
        """
        url = f"{self.base_url}/api/cart"
        
        try:
            response = self.session.get(url)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {"items": [], "count": 0, "error": str(e)}
    
    def add_to_cart(self, question_id: str) -> Dict[str, Any]:
        """Add a question to cart"""
        url = f"{self.base_url}/api/cart"
        data = {"question_id": question_id}
        
        try:
            response = self.session.post(url, json=data)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            if hasattr(e, 'response') and e.response is not None:
                try:
                    return e.response.json()
                except:
                    return {"error": f"Server error: {e.response.status_code}"}
            return {"error": str(e)}
    
    def remove_from_cart(self, cart_id: str) -> Dict[str, Any]:
        """Remove an item from cart"""
        url = f"{self.base_url}/api/cart/{cart_id}"
        
        try:
            response = self.session.delete(url)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            if hasattr(e, 'response') and e.response is not None:
                try:
                    return e.response.json()
                except:
                    return {"error": f"Server error: {e.response.status_code}"}
            return {"error": str(e)}
    
    def clear_cart(self) -> Dict[str, Any]:
        """Clear all items from cart"""
        url = f"{self.base_url}/api/cart/clear"
        
        try:
            response = self.session.post(url)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {"error": str(e)}
    
    # ================== Assemblies/Exams ==================
    
    def get_assemblies(self) -> Dict[str, Any]:
        """
        Get user's exam assemblies
        
        Returns:
            dict: {'items': [...]}
        """
        url = f"{self.base_url}/api/assemblies"
        
        try:
            response = self.session.get(url)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {"items": [], "error": str(e)}
    
    def create_assembly(self, title: str, description: str = "", 
                       question_ids: list = None) -> Dict[str, Any]:
        """Create a new exam assembly"""
        url = f"{self.base_url}/api/assemblies"
        data = {
            "title": title,
            "description": description,
            "question_ids": question_ids or []
        }
        
        try:
            response = self.session.post(url, json=data)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            if hasattr(e, 'response') and e.response is not None:
                try:
                    return e.response.json()
                except:
                    return {"error": f"Server error: {e.response.status_code}"}
            return {"error": str(e)}
    
    def get_assembly(self, assembly_id: str) -> Dict[str, Any]:
        """Get assembly details with questions"""
        url = f"{self.base_url}/api/assemblies/{assembly_id}"
        
        try:
            response = self.session.get(url)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            if hasattr(e, 'response') and e.response is not None:
                try:
                    return e.response.json()
                except:
                    return {"error": f"Server error: {e.response.status_code}"}
            return {"error": str(e)}
    
    # ================== User Statistics ==================
    
    def get_user_stats(self) -> Dict[str, Any]:
        """
        Get current user's statistics
        
        Returns:
            dict: {'questions_used': int, 'exams_created': int, 'cart_items': int, 'questions_shared': int}
        """
        url = f"{self.base_url}/api/users/me/stats"
        
        try:
            response = self.session.get(url)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {
                "questions_used": 0,
                "exams_created": 0,
                "cart_items": 0,
                "questions_shared": 0,
                "error": str(e)
            }
    
    def get_recommendations(self, limit: int = 10) -> Dict[str, Any]:
        """
        Get AI-recommended questions based on user profile and activity
        
        Args:
            limit: Maximum number of recommendations to return
        
        Returns:
            dict: {'recommendations': [...], 'count': int}
        """
        url = f"{self.base_url}/api/users/me/recommendations"
        params = {"limit": limit}
        
        try:
            response = self.session.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {"recommendations": [], "count": 0, "error": str(e)}
    
    # ================== Upload Questions ==================
    
    def upload_questions(self, file=None, questions=None) -> Dict[str, Any]:
        """
        Upload questions via file or JSON payload
        
        Args:
            file: File object (CSV or JSON)
            questions: List of question dicts or single dict
        
        Returns:
            dict: {'success': bool, 'inserted': int, 'question_ids': [...], 'errors': [...]}
        """
        url_path = "/api/questions/upload"
        try:
            return self._post_with_fallback(url_path, file=file, json_payload=(None if file else (questions if not isinstance(questions, list) else {"questions": questions})))
        except Exception as e:
            return {"error": str(e)}
    
    def upload_multi_format(self, file) -> Dict[str, Any]:
        """
        Upload questions from multi-format files (PDF, HTML, Word, R, ZIP, etc.)
        
        Args:
            file: File object (PDF, HTML, DOCX, R, TXT, MD, ZIP)
        
        Returns:
            dict: {'success': bool, 'inserted': int, 'question_ids': [...], 'errors': [...]}
        """
        url_path = "/api/questions/upload_multi_format"
        try:
            return self._post_with_fallback(url_path, file=file)
        except Exception as e:
            return {"error": str(e)}

    def _post_with_fallback(self, path: str, file=None, json_payload=None, timeout: int = 60) -> Dict[str, Any]:
        """Try POSTing to a list of candidate base URLs until one succeeds.

        Args:
            path: API path starting with '/'
            file: file object for multipart upload
            json_payload: JSON body for application/json POSTs
            timeout: request timeout in seconds

        Returns:
            Parsed JSON response from the first successful candidate.
        """
        last_err = None
        for base in self._candidates:
            url = base.rstrip('/') + path
            try:
                if file:
                    files = {'file': file}
                    resp = self.session.post(url, files=files, timeout=timeout)
                else:
                    resp = self.session.post(url, json=json_payload, timeout=timeout)
                resp.raise_for_status()
                # adopt the working base for future calls
                self.base_url = base
                return resp.json()
            except requests.exceptions.RequestException as e:
                last_err = e
                # try next candidate after rewinding file if needed
                try:
                    file.seek(0)
                except Exception:
                    pass
                continue
        # If none succeeded, raise the last exception (or return a normalized error)
        if last_err is not None:
            if hasattr(last_err, 'response') and last_err.response is not None:
                try:
                    return last_err.response.json()
                except Exception:
                    return {"error": f"Server error: {getattr(last_err, 'response', '')}"}
            return {"error": str(last_err)}
        return {"error": "Unknown error while posting to backend"}
    
    def update_question(self, question_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        """Update a question"""
        url = f"{self.base_url}/api/questions/{question_id}"
        
        try:
            response = self.session.put(url, json=updates)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            if hasattr(e, 'response') and e.response is not None:
                try:
                    return e.response.json()
                except:
                    return {"error": f"Server error: {e.response.status_code}"}
            return {"error": str(e)}
    
    # ================== Version History ==================
    
    def get_versions(self, question_id: str) -> Dict[str, Any]:
        """
        Get version history for a question
        
        Returns:
            dict: {'versions': [...], 'count': int}
        """
        url = f"{self.base_url}/api/questions/{question_id}/versions"
        
        try:
            response = self.session.get(url)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {"versions": [], "count": 0, "error": str(e)}
    
    def get_diff(self, question_id: str, rev_from: str, rev_to: str) -> Dict[str, Any]:
        """
        Get HTML diff between two versions
        
        Returns:
            dict: {'html': '<table>...</table>'}
        """
        url = f"{self.base_url}/api/questions/{question_id}/diff"
        params = {"from": rev_from, "to": rev_to}
        
        try:
            response = self.session.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            if hasattr(e, 'response') and e.response is not None:
                try:
                    return e.response.json()
                except:
                    return {"error": f"Server error: {e.response.status_code}"}
            return {"error": str(e)}
    
    # ================== Similar Questions ==================
    
    def get_similar(self, question_id: str, k: int = 10) -> Dict[str, Any]:
        """
        Find similar questions
        
        Returns:
            dict: {'similar': [...], 'count': int}
        """
        url = f"{self.base_url}/api/questions/{question_id}/similar"
        params = {"k": k}
        
        try:
            response = self.session.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {"similar": [], "count": 0, "error": str(e)}
    
    # ================== Create Variant ==================
    
    def create_variant(self, question_id: str, payload: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Create a variant of a question
        
        Returns:
            dict: {'success': bool, 'new_id': str, 'title': str}
        """
        url = f"{self.base_url}/api/questions/{question_id}/variant"
        
        try:
            response = self.session.post(url, json=payload or {})
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            if hasattr(e, 'response') and e.response is not None:
                try:
                    return e.response.json()
                except:
                    return {"error": f"Server error: {e.response.status_code}"}
            return {"error": str(e)}
    
    # ================== Auto-Build Assembly ==================
    
    def auto_build(self, title: str, constraints: Dict[str, Any]) -> Dict[str, Any]:
        """
        Auto-build an assembly based on constraints
        
        Args:
            title: Assembly title
            constraints: Dict with keys like num_questions, difficulty_mix, composition, etc.
        
        Returns:
            dict: {'success': bool, 'assembly_id': str, 'selected': [...], 'count': int}
        """
        url = f"{self.base_url}/api/assemblies/auto_build"
        data = {
            "title": title,
            "constraints": constraints
        }
        
        try:
            response = self.session.post(url, json=data)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            if hasattr(e, 'response') and e.response is not None:
                try:
                    return e.response.json()
                except:
                    return {"error": f"Server error: {e.response.status_code}"}
            return {"error": str(e)}
    
    # ================== User Courses API ==================
    
    def get_user_courses(self) -> Dict[str, Any]:
        """
        Get current user's course list
        
        Returns:
            dict: {'courses': [...], 'count': int}
        """
        url = f"{self.base_url}/api/users/me/courses"
        
        try:
            response = self.session.get(url)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {"courses": [], "count": 0, "error": str(e)}
    
    def add_user_course(self, course_code: str, semester: str, status: str = "To Be Taught") -> Dict[str, Any]:
        """
        Add a course to user's list
        
        Args:
            course_code: Module code (e.g., DSA3101)
            semester: Semester string (e.g., "AY23/24 Sem 1")
            status: One of "Completed", "In Progress", "To Be Taught"
        
        Returns:
            dict: {'success': bool, 'course': {...}}
        """
        url = f"{self.base_url}/api/users/me/courses"
        data = {
            "course_code": course_code,
            "semester": semester,
            "status": status
        }
        
        try:
            response = self.session.post(url, json=data)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            if hasattr(e, 'response') and e.response is not None:
                try:
                    return e.response.json()
                except:
                    return {"error": f"Server error: {e.response.status_code}"}
            return {"error": str(e)}
    
    def update_user_course(self, course_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update a course in user's list
        
        Args:
            course_id: Course record ID
            updates: Dict with optional keys: course_code, semester, status
        
        Returns:
            dict: {'success': bool, 'course': {...}}
        """
        url = f"{self.base_url}/api/users/me/courses/{course_id}"
        
        try:
            response = self.session.put(url, json=updates)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            if hasattr(e, 'response') and e.response is not None:
                try:
                    return e.response.json()
                except:
                    return {"error": f"Server error: {e.response.status_code}"}
            return {"error": str(e)}
    
    def delete_user_course(self, course_id: str) -> Dict[str, Any]:
        """
        Delete a course from user's list
        
        Args:
            course_id: Course record ID
        
        Returns:
            dict: {'success': bool}
        """
        url = f"{self.base_url}/api/users/me/courses/{course_id}"
        
        try:
            response = self.session.delete(url)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            if hasattr(e, 'response') and e.response is not None:
                try:
                    return e.response.json()
                except:
                    return {"error": f"Server error: {e.response.status_code}"}
            return {"error": str(e)}
    
    def get_nusmods_modules(self) -> Dict[str, Any]:
        """
        Fetch filtered module codes from NUSMods API
        Returns modules starting with DSA, DSE, DSS, or ST
        
        Returns:
            dict: {'modules': [...], 'count': int}
        """
        url = f"{self.base_url}/api/nusmods/modules"
        
        try:
            response = self.session.get(url)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {"modules": [], "count": 0, "error": str(e)}
        
    
    # ================== Export Assembly ==================    
    def export_assembly(self, assembly_id: int, export_format: str) -> Tuple[Optional[bytes], Optional[str], Optional[str]]:
        """
        Export an assembly in a given format.

        Args:
            assembly_id (int): The assembly ID to export.
            export_format (str): One of "pdf", "markdown", or "qti".

        Returns:
            (file_data, mime_type, error_message)
        """
        url = f"{self.base_url}/api/assemblies/{assembly_id}/export"
        params = {"format": export_format.lower()}

        headers = {"Authorization": f"Bearer {self.token}"}

        try:
            response = self.session.get(url, params=params)

            if response.status_code != 200:
                try:
                    msg = response.json().get("error", response.text)
                except Exception:
                    msg = response.text
                return None, None, msg

            if export_format == "pdf":
                return response.content, "application/pdf", None
            elif export_format == "markdown":
                return response.text, "text/markdown", None
            elif export_format in ("qti", "xml"):
                return response.text, "application/xml", None
            else:
                return None, None, f"Unsupported format: {export_format}"

        except requests.exceptions.RequestException as e:
            return None, None, str(e)
    
    # ================== Health Check ==================
    
    def health_check(self) -> Dict[str, Any]:
        """Check if API is healthy"""
        url = f"{self.base_url}/health"
        
        try:
            response = self.session.get(url, timeout=5)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {"status": "error", "error": str(e)}


# Global API client instance
api_client = APIClient()
