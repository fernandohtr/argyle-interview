# Investigation Process & Solution Development

## 1. Initial Analysis

### 1.1 Site Structure Assessment
- Analyzed books.toscrape.com to understand the data structure
- Identified pagination system (50 pages with ~20 books each)
- Evaluated extractable data from book detail pages:
  - Title
  - UPC
  - Product Type
  - Price (displayed, excl/incl tax)
  - Tax
  - Availability
  - Number of reviews
  - Rating
  - Description
  - Image URL
  - Category

### 1.2 Technology Evaluation
**Playwright vs requests + BeautifulSoup:**
- Despite Playwright being mentioned in interviews and job requirements, initial investigation revealed it was unnecessary
- **Key finding**: The site delivers fully server-side rendered HTML
- No client-side JavaScript rendering required
- Decision: Use `requests` + `BeautifulSoup` for simplicity and performance
- **Note**: Playwright would be essential if the site used client-side rendering (React, Vue, etc.)

## 2. Architecture Design

### 2.1 Why Use an Asynchronous Queue?
**Problem**: Need to scrape hundreds of books efficiently
- Sequential scraping would be extremely slow (~50 pages × 20 books = 1000+ HTTP requests)
- Parallel execution is essential for reasonable performance
- Need to discover pagination dynamically before processing pages

**Solution**: Multi-level asynchronous task queue with Celery

### 2.2 Architecture Comparison

#### Three-Level Approach (Selected)
**Levels:**
1. **Pagination Discovery**: Discover total number of pages
2. **Page Scraping**: Process each catalogue page in parallel
3. **Book Detail Extraction**: Scrape individual book pages in parallel

**Advantages:**
- Maximum parallelization (50 pages × 20 books = 1000+ parallel tasks)
- Better failure isolation (one book failure doesn't affect others)
- Demonstrates advanced Celery capabilities
- ~10x faster execution with proper parallelization

**Challenges:**
- More complex result aggregation
- Higher Redis memory usage (many task results)
- Need to handle rate limiting carefully

#### Two-Level Approach (Alternative Considered)
**Levels:**
1. **Category Discovery**: Find all categories
2. **Book Scraping**: Process books within each category

**Advantages:**
- Simpler to implement and debug
- Easier result collection
- Natural rate limiting (bounded by category count)

**Disadvantages:**
- Slower overall execution
- Less impressive demonstration of capabilities
- Not optimal for books.toscrape.com structure (organized by pagination, not categories)

**Decision**: Three-level approach for maximum performance

## 3. Technical Implementation Decisions

### 3.1 Result Exposure Strategy
**Considered Options:**
1. File output (JSON) - **Selected**
2. REST API with FastAPI
3. Database storage with query interface

**Decision**: Stuck to file output per requirements
- Simplest approach meeting specifications
- In production, would add REST API + database for:
  - Result querying and filtering
  - Historical scraping data
  - Real-time progress monitoring

### 3.2 Data Storage
- JSON file output with structured format
- Metadata tracking (timestamp, duration, totals)
- Organized by categories for easy navigation
- Books sorted alphabetically within categories

### 3.3 Error Handling Strategy
- Graceful failure at individual book level
- Failed books don't block entire pipeline
- Comprehensive logging for debugging
- Retry mechanism with exponential backoff

## 4. Trade-offs & Considerations

### 4.1 Performance vs. Complexity
- Chose performance with acceptable complexity increase
- Result aggregation adds complexity but enables parallelization
- Clear separation of concerns makes debugging manageable

### 4.2 Memory vs. Speed
- Redis stores all intermediate results
- Higher memory usage acceptable for dramatic speed improvement
- Could implement result streaming for lower memory footprint

### 4.3 Rate Limiting
- Risk of overwhelming target server with parallel requests
- Implemented configurable rate limiting (5 requests/second)
- Celery task throttling to prevent request spikes

## 5. Testing Strategy

### 5.1 Unit Tests
- Comprehensive pytest suite for all scraping methods
- Mock HTTP responses using fixtures
- Test edge cases (missing data, malformed HTML)
- Parametrized tests for rating values

### 5.2 Fixtures
- Saved real HTML samples from target site
- Ensures tests remain valid even offline
- home.html: Pagination structure
- detail.html: Book detail page structure

## 6. Production Readiness

### 6.1 Implemented
- Containerization with Docker
- Comprehensive logging
- Error handling and retries
- Result aggregation
- Monitoring (Flower dashboard)
- Unit tests

### 6.2 Future Enhancements
- Add REST API for result querying
- Implement database storage (PostgreSQL or MongoDB)
- Implement data versioning
- Add performance metrics collection (opentelemetry)
