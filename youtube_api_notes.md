# YouTube API Integration for Posting Chapters

## Requirements to Post Chapters as Comments

### 1. YouTube Data API v3 Setup
- **Create Google Cloud Project**: https://console.cloud.google.com/
- **Enable YouTube Data API v3** for the project
- **Create OAuth 2.0 Credentials** (required for posting comments)
- **Download credentials JSON file**

### 2. Python Dependencies
```bash
pip install google-auth-oauthlib google-auth-httplib2 google-api-python-client
```

### 3. OAuth Flow
YouTube requires OAuth authentication to post comments (can't use simple API key):
- User must authorize the application
- First run will open browser for consent
- Token stored locally for future use
- Requires these scopes:
  - `https://www.googleapis.com/auth/youtube.force-ssl`

### 4. API Quota Considerations
YouTube API has daily quota limits:
- **Default quota**: 10,000 units per day
- **Posting a comment**: 50 units
- **Maximum comments per day**: ~200 comments (with default quota)
- **Cost**: Free within quota limits

For your use case (6 lectures/week = 24/month):
- Well within quota limits
- No additional cost

### 5. Implementation Steps

#### A. Post Chapters to Video Description (RECOMMENDED)
**Pros:**
- More visible to students
- Shows in video timeline automatically
- No quota cost for reading
- Updates require video edit permission

**Cons:**
- Requires channel owner access
- Can't be automated without channel credentials

#### B. Post as Top Comment (ALTERNATIVE)
**Pros:**
- Can be automated
- Visible at top of comments
- Easy to update/delete

**Cons:**
- Uses API quota (50 units per comment)
- May get buried in comments
- Doesn't show in timeline
- Requires OAuth authentication

### 6. Recommended Approach

**Option 1: Manual Copy/Paste to Description**
- Generate chapters with our script
- Manually copy to video description
- YouTube automatically creates timeline markers
- No API needed
- **SIMPLEST AND MOST EFFECTIVE**

**Option 2: Automated Comment Posting**
- Use YouTube API to post as comment
- Requires OAuth setup
- Good for batch processing
- Comment can be pinned

**Option 3: Description API Update (Advanced)**
- Requires OAuth with channel owner credentials
- Can programmatically update video descriptions
- Most powerful but most complex setup

### 7. Sample Implementation (Comment Posting)

```python
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
import pickle
import os

class YouTubeChapterPoster:
    def __init__(self, credentials_file='client_secrets.json'):
        self.SCOPES = ['https://www.googleapis.com/auth/youtube.force-ssl']
        self.youtube = self._get_authenticated_service(credentials_file)

    def _get_authenticated_service(self, credentials_file):
        # Check for stored credentials
        if os.path.exists('token.pickle'):
            with open('token.pickle', 'rb') as token:
                credentials = pickle.load(token)
        else:
            # Run OAuth flow
            flow = InstalledAppFlow.from_client_secrets_file(
                credentials_file, self.SCOPES)
            credentials = flow.run_local_server(port=0)

            # Save credentials
            with open('token.pickle', 'wb') as token:
                pickle.dump(credentials, token)

        return build('youtube', 'v3', credentials=credentials)

    def post_chapters_as_comment(self, video_id, chapters_text):
        request = self.youtube.commentThreads().insert(
            part="snippet",
            body={
                "snippet": {
                    "videoId": video_id,
                    "topLevelComment": {
                        "snippet": {
                            "textOriginal": f"📚 CHAPTERS:\n\n{chapters_text}"
                        }
                    }
                }
            }
        )
        response = request.execute()
        return response['id']
```

### 8. Security Considerations
- **OAuth credentials**: Store securely, never commit to git
- **Token files**: Add to .gitignore
- **API key**: Store in API_KEYS.txt (already implemented)
- **Scope limits**: Only request necessary permissions

### 9. Next Steps

Which approach do you prefer?

1. **Keep it simple**: Just generate chapters, copy manually to description
2. **Semi-automated**: Generate + post as comments via API
3. **Fully automated**: Generate + update video descriptions via API

Let me know and I can implement your preferred option!
