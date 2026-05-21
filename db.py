from pymongo import MongoClient
import logging

logger = logging.getLogger(__name__)

# MongoDB Connection String connecting to local default instance
MONGO_URI = "mongodb://localhost:27017/"

try:
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    # Removing client.server_info() to avoid blocking on startup
    logger.info("✅ MongoDB client initialized (lazy connection).")
except Exception as e:
    logger.error(f"❌ MongoDB initialization failed. Error: {e}")

# Select the specialized database
db = client['rag_app']

# Initialize Collections
users_collection = db['users']
chats_collection = db['chats']

# Create standard indexes for efficient lookup queries
# unique email prevents duplicate registrations
users_collection.create_index("email", unique=True)
chats_collection.create_index("user_id")
chats_collection.create_index("chat_id", unique=True)
