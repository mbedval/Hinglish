/**
 * Brand & Social Text Styles Library Helper (brand-styles.js)
 * Reusable JS API for applying, rendering, and managing brand font styles.
 */

(function (global) {
  'use strict';

  const PRESETS = [
    { id: 'instagram', name: 'Instagram', description: 'Radiant sunset gradient & modern typography' },
    { id: 'tumblr', name: 'Tumblr', description: 'Deep ocean dark moody serif font aesthetic' },
    { id: 'facebook', name: 'Facebook', description: 'Signature electric blue clean layout' },
    { id: 'shorts', name: 'YouTube Shorts', description: 'High-intensity red-hot pulse bold display' },
    { id: 'tiktok', name: 'TikTok', description: 'Neon glitch cyan & magenta duotone' },
    { id: 'discord', name: 'Discord', description: 'Blurple gaming dark mode glow' },
    { id: 'spotify', name: 'Spotify', description: 'Emerald electric green soundscape' },
    { id: 'cyberpunk', name: 'Cyberpunk', description: 'Futuristic glowing yellow & neon pink display' },
    { id: 'netflix', name: 'Netflix', description: 'Cinematic bold crimson red' },
    { id: 'twitch', name: 'Twitch', description: 'Purple pixel stream synth accent' },
    { id: 'snapchat', name: 'Snapchat', description: 'Vibrant ghost yellow badge' },
    { id: 'linkedin', name: 'LinkedIn', description: 'Professional corporate blue' },
    { id: 'threads', name: 'Threads', description: 'Minimalist sleek dark mono aesthetic' }
  ];

  const BrandStyles = {
    presets: PRESETS,

    /**
     * Apply brand style to a target element or selector
     * @param {HTMLElement|string} el - DOM element or selector string
     * @param {string} brand - Brand name (e.g. 'instagram')
     * @param {string} mode - 'text' (Option 1) or 'container' / 'box' (Option 2)
     */
    apply(el, brand = 'instagram', mode = 'text') {
      const element = typeof el === 'string' ? document.querySelector(el) : el;
      if (!element) return;

      // Base class
      element.classList.add('brand-style');
      element.setAttribute('data-brand', brand.toLowerCase());
      element.setAttribute('data-mode', mode.toLowerCase());
      return element;
    },

    /**
     * Wrap custom text string with a styled HTML element string
     * @param {string} text - Input text string (e.g. "Hello World")
     * @param {string} brand - Brand preset name
     * @param {string} mode - 'text' or 'container'
     * @param {string} tag - HTML tag to use (default: 'span')
     */
    renderToString(text, brand = 'instagram', mode = 'text', tag = 'span') {
      return `<${tag} class="brand-style" data-brand="${brand.toLowerCase()}" data-mode="${mode.toLowerCase()}">${text}</${tag}>`;
    },

    /**
     * Get HTML + CSS snippet to copy
     */
    getCodeSnippet(text, brand = 'instagram', mode = 'text') {
      const b = brand.toLowerCase();
      const m = mode.toLowerCase();
      const htmlSnippet = `<span class="brand-style" data-brand="${b}" data-mode="${m}">${text}</span>`;
      const classSnippet = `<span class="brand-${m === 'text' ? 'text' : 'box'}-${b}">${text}</span>`;
      return { htmlSnippet, classSnippet };
    },

    /**
     * List all supported brand presets
     */
    listPresets() {
      return PRESETS;
    }
  };

  // Export module globally
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = BrandStyles;
  } else {
    global.BrandStyles = BrandStyles;
  }
})(typeof window !== 'undefined' ? window : this);
