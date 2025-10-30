// Environment configuration for API URLs
const env = {
  // API base URL - change this based on environment
  API_URL: import.meta.env.VITE_API_URL || 'http://localhost:8000',
  
  // Other environment variables can be added here
  NODE_ENV: import.meta.env.MODE || 'development',
  
  // Feature flags
  FEATURES: {
    enableRagSearch: true,
    enableLayoutExtraction: true,
    enableDocumentTransformation: true,
  }
};

export default env;