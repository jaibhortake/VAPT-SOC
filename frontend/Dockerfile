# Use Node.js image
FROM node:18

# Set working directory
WORKDIR /app

# Copy all React files
COPY . .

# Install React dependencies
RUN npm install

# Build the production-ready React app
RUN npm run build

# Install serve to serve the static build
RUN npm install -g serve

# Expose port 3000
EXPOSE 3000

# Start the React app
CMD ["serve", "-s", "build"]
