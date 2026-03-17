#!/usr/bin/env python3
"""
Instagram Video Extractor - Browser Extension Helper
This creates a JavaScript bookmarklet to extract video data from Instagram
"""

bookmarklet_code = """
// Instagram Video Data Extractor Bookmarklet
javascript:(function(){
  const results = [];
  
  // Find all video posts on the current profile page
  const posts = document.querySelectorAll('a[href*="/p/"], a[href*="/reel/"]');
  
  console.log('Found', posts.length, 'posts');
  
  posts.forEach((post, index) => {
    const url = post.href;
    
    // Try to get image/video element
    const img = post.querySelector('img');
    const altText = img ? img.alt : '';
    
    results.push({
      index: index + 1,
      url: url,
      alt: altText
    });
  });
  
  // Download as JSON
  const dataStr = JSON.stringify(results, null, 2);
  const dataBlob = new Blob([dataStr], {type: 'application/json'});
  const url = URL.createObjectURL(dataBlob);
  const link = document.createElement('a');
  link.href = url;
  link.download = 'instagram_posts.json';
  link.click();
  
  alert('Extracted ' + results.length + ' posts!');
})();
"""

print("="*70)
print("Instagram Video Extractor - Bookmarklet Method")
print("="*70)
print("\nSince Instagram blocks automated logins, here's a SIMPLE solution:")
print("\n1. I'll use the browser tool to visit each profile")
print("2. Extract video URLs and basic data directly from the page")
print("3. No login required - uses your existing browser session")
print("\nThis is the EASIEST and MOST RELIABLE method!")
print("="*70)
