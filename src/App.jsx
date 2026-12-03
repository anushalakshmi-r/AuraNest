import { useEffect, useMemo, useRef, useState } from "react";
import { Link, Route, Routes, useLocation, useNavigate, useParams } from "react-router-dom";
import { ArrowDown, ArrowLeft, ArrowRight, ArrowUpRight, Check, ClipboardList, FileText, Heart, LayoutDashboard, Menu, Minus, Package, Plus, Search, Send, Shapes, ShoppingBag, SlidersHorizontal, Sparkles, Star, Tag, Truck, Users, X, Youtube } from "lucide-react";
import { FaFacebookF, FaInstagram, FaPinterestP, FaWhatsapp } from "react-icons/fa";
import { api, imageUrl, money } from "./api";

const initialConfig = {
  site_name: "AuraNest", tagline: "A softer place to land.", announcement: "A little something for your home â€” enjoy complimentary shipping over â‚¹4,999.",
  hero_title: "A home that feels\nlike coming home.", hero_description: "Thoughtfully chosen pieces for slow mornings, long conversations, and all the little moments in between.", hero_image: "https://images.unsplash.com/photo-1600210492486-724fe5c67fb0?auto=format&fit=crop&w=2200&q=90",
  hero_cta: "Explore the collection", hero_link: "/shop", primary_color: "#A67C2E", accent_color: "#E8C87E", background_color: "#F5EBDD", footer_note: "Made for the way you live.", contact_email: "hello@auranest.in", currency: "INR", delivery_fee: 199, free_shipping_threshold: 4999,
  logo_url: "", favicon_url: "", font_family: "DM Sans",
  navigation_links: [{ label: "Shop", url: "/shop" }, { label: "Categories", url: "/categories" }, { label: "Our Story", url: "/about" }, { label: "Contact Us", url: "/contact" }],
  footer_links: [{ label: "Contact us", url: "/contact" }, { label: "Track an order", url: "/track-order" }, { label: "My account", url: "/account" }, { label: "Privacy", url: "/privacy" }, { label: "Terms", url: "/terms" }],
  social_links: { instagram: "", facebook: "", pinterest: "", youtube: "" }, whatsapp_phone: "", home_sections: ["categories", "featured", "bestsellers", "new_arrivals", "offers", "story", "benefits"],
  home_categories_title: "A little room to explore", home_featured_title: "Objects for the everyday",
  home_bestsellers_title: "The much-loved pieces", home_new_arrivals_title: "Just found their way here",
  offer_title: "A little something for your home.", offer_description: "Find a thoughtful detail for every room, and make the everyday feel special.",
  offer_image: "https://images.unsplash.com/photo-1618221195710-dd6b41faaea6?auto=format&fit=crop&w=1400&q=85",
  offer_cta: "Explore the collection", offer_link: "/shop",
  home_story_image: "https://images.unsplash.com/photo-1616486029423-aaa4789e8c9a?auto=format&fit=crop&w=1200&q=85",
  home_story_title: "Pieces with a little more soul.",
  home_story_description: "Good design doesnâ€™t ask for attention. It earns a place in your everyday â€” made thoughtfully, chosen to last, and loved a little more each day.",
  home_benefits: [{ title: "A little care, all the way home", caption: "Complimentary delivery over â‚¹4,999" }, { title: "Made to be kept", caption: "Considered pieces, chosen for lasting" }, { title: "Here when you need us", caption: "A real person, just a note away" }],
};

function useStore() {
  const [config, setConfig] = useState(initialConfig);
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [apiError, setApiError] = useState("");
  const refresh = async () => {
    setLoading(true);
    try {
      const preview = new URLSearchParams(window.location.search).get("preview") === "1";
      const data = await api(`/storefront/${preview ? "?preview=1" : ""}`);
      setConfig({ ...initialConfig, ...data.settings });
      setProducts(data.products || []);
      setCategories(data.categories || []);
      setApiError("");
    } catch (error) {
      setApiError(error.message);
    } finally { setLoading(false); }
  };
  useEffect(() => { refresh(); }, []);
  return { config, products, categories, loading, apiError, refresh };
}

function storedArray(key) {
  try {
    const value = JSON.parse(localStorage.getItem(key) || "[]");
    return Array.isArray(value) ? value : [];
  } catch {
    return [];
  }
}

function StoreImage({ src, alt, ...props }) {
  const [failed, setFailed] = useState(false);
  useEffect(() => setFailed(false), [src]);
  return <img {...props} src={failed ? "/auranest-image-fallback.svg" : imageUrl(src)} alt={alt || "AuraNest home and living piece"} onError={() => setFailed(true)} />;
}

function BrandLogo({ config, light = false }) {
  const [failed, setFailed] = useState(false);
  useEffect(() => setFailed(false), [config.logo_url, light]);
  return config.logo_url && !failed
    ? <img src={config.logo_url} onError={() => setFailed(true)} alt="AuraNest" className={`mx-auto h-20 w-[380px] object-contain ${light ? "brightness-0 invert" : ""}`} />
    : <span className={`serif mx-auto flex h-20 w-[380px] items-center justify-center whitespace-nowrap text-2xl ${light ? "text-white" : "text-[#1A1A1A]"}`}>{config.site_name || "AuraNest"}</span>;
}

function BackToShop() {
  return <Link to="/shop" className="inline-flex min-h-20 items-center gap-2 border border-[var(--brand)] px-5 py-3 text-xs font-medium text-[var(--brand)] transition hover:bg-[var(--brand)] hover:text-white">
    <ArrowLeft size={15} />Back to Shop
  </Link>;
}

const SOCIAL_NETWORKS = ["instagram", "facebook", "pinterest", "youtube"];
const FEATURED_SOCIAL_NETWORKS = ["whatsapp", "instagram", "pinterest", "facebook"];
const SOCIAL_HOME_URLS = {
  whatsapp: "https://www.whatsapp.com/",
  instagram: "https://www.instagram.com/",
  pinterest: "https://www.pinterest.com/",
  facebook: "https://www.facebook.com/",
};
const SOCIAL_BRAND_STYLES = {
  whatsapp: { icon: "text-[#25D366]", hover: "hover:bg-[#25D366] hover:border-[#25D366]" },
  instagram: { icon: "text-[#E4405F]", hover: "hover:bg-gradient-to-br hover:from-[#FCAF45] hover:via-[#E4405F] hover:to-[#833AB4] hover:border-[#E4405F]" },
  pinterest: { icon: "text-[#E60023]", hover: "hover:bg-[#E60023] hover:border-[#E60023]" },
  facebook: { icon: "text-[#1877F2]", hover: "hover:bg-[#1877F2] hover:border-[#1877F2]" },
};

function isSocialProfileUrl(network, value) {
  if (typeof value !== "string" || !value.trim()) return false;
  try {
    const url = new URL(value);
    const hosts = {
      instagram: ["instagram.com"],
      facebook: ["facebook.com"],
      pinterest: ["pinterest.com"],
      youtube: ["youtube.com", "youtu.be"],
    }[network];
    return url.protocol === "https:"
      && hosts?.some((host) => url.hostname === host || url.hostname.endsWith(`.${host}`))
      && url.pathname.split("/").filter(Boolean).length > 0;
  } catch {
    return false;
  }
}

function SocialIcon({ network }) {
  if (network === "whatsapp") return <FaWhatsapp size={20} aria-hidden="true" />;
  if (network === "instagram") return <FaInstagram size={19} aria-hidden="true" />;
  if (network === "pinterest") return <FaPinterestP size={19} aria-hidden="true" />;
  if (network === "facebook") return <FaFacebookF size={18} aria-hidden="true" />;
  if (network === "youtube") return <Youtube size={19} strokeWidth={1.6} />;
  return null;
}

function SocialLinks({ config, className = "" }) {
  const networks = [
    ...FEATURED_SOCIAL_NETWORKS,
    ...(isSocialProfileUrl("youtube", config.social_links?.youtube) ? ["youtube"] : []),
  ];
  const profileUrl = (network) => SOCIAL_HOME_URLS[network]
    || (isSocialProfileUrl(network, config.social_links?.[network]) ? config.social_links[network] : "");

  return <div className={`flex flex-wrap gap-3 ${className}`} aria-label="Social media links">
    {networks.map((network) => {
      const url = profileUrl(network);
      const label = network === "whatsapp" ? "WhatsApp" : network[0].toUpperCase() + network.slice(1);
      const contents = <SocialIcon network={network} />;
      const brandStyle = SOCIAL_BRAND_STYLES[network] || { icon: "text-current", hover: "hover:bg-[var(--brand)] hover:border-[var(--brand)]" };
      return url
        ? <a key={network} href={url} target="_blank" rel="noopener noreferrer" aria-label={label} title={label} className={`group inline-flex h-11 w-11 items-center justify-center rounded-full border border-black/10 bg-white/90 shadow-sm transition-all duration-200 ease-out hover:scale-110 hover:text-white active:scale-95 focus-visible:outline-offset-4 motion-reduce:transform-none ${brandStyle.hover}`}><span className={`${brandStyle.icon} transition-colors duration-200 group-hover:text-white`}>{contents}</span></a>
        : null;
    })}
  </div>;
}

function App() {
  const location = useLocation();
  const store = useStore();
  const [cart, setCart] = useState(() => storedArray("auranest_cart"));
  const [wishlist, setWishlist] = useState(() => storedArray("auranest_wishlist"));
  const [searchOpen, setSearchOpen] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [toast, setToast] = useState("");
  const clearCart = () => setCart([]);
  useEffect(() => localStorage.setItem("auranest_cart", JSON.stringify(cart)), [cart]);
  useEffect(() => localStorage.setItem("auranest_wishlist", JSON.stringify(wishlist)), [wishlist]);
  useEffect(() => {
    setSearchOpen(false);
    setMenuOpen(false);
  }, [location.pathname]);
  useEffect(() => {
    if (!localStorage.getItem("auranest_token")) return undefined;
    let active = true;
    const guestCart = storedArray("auranest_cart");
    const guestWishlist = storedArray("auranest_wishlist");
    Promise.all([
      api("/cart/merge/", { method: "POST", body: JSON.stringify({ items: guestCart.map((item) => ({ product: item.id, quantity: item.quantity })) }) }),
      api("/wishlist/"),
    ]).then(async ([savedCart, savedWishlist]) => {
      if (!active) return;
      setCart(savedCart);
      const mergedWishlist = [...new Set([...savedWishlist.product_ids, ...guestWishlist])];
      await Promise.all(mergedWishlist.filter((id) => !savedWishlist.product_ids.includes(id)).map((id) => api(`/wishlist/${id}/`, { method: "POST" })));
      if (active) setWishlist(mergedWishlist);
    }).catch((error) => { if (active) setToast(error.message); });
    return () => { active = false; };
  }, []);
  useEffect(() => {
    if (store.products.length) {
      setCart((items) => items.map((item) => {
        const latest = store.products.find((product) => product.id === item.id);
        return latest ? { ...latest, quantity: item.quantity } : item;
      }));
    }
  }, [store.products]);
  useEffect(() => {
    document.documentElement.style.setProperty("--brand", store.config.primary_color);
    document.documentElement.style.setProperty("--paper", store.config.background_color);
    document.documentElement.style.setProperty("--accent", store.config.accent_color);
    document.body.style.fontFamily = `"${store.config.font_family || "DM Sans"}", sans-serif`;
    document.title = `${store.config.site_name} â€” Home & Living`;
    if (store.config.favicon_url) {
      let favicon = document.querySelector('link[rel="icon"]');
      if (!favicon) { favicon = document.createElement("link"); favicon.rel = "icon"; document.head.appendChild(favicon); }
      favicon.href = store.config.favicon_url;
    }
  }, [store.config]);
  const notify = (message) => { setToast(message); window.setTimeout(() => setToast(""), 2600); };
  const addToCart = (product, quantity = 1) => {
    const existing = cart.find((item) => item.id === product.id);
    const nextQuantity = (existing?.quantity || 0) + quantity;
    if (product.stock < 1) { notify("This piece is currently out of stock."); return false; }
    if (nextQuantity > product.stock) { notify(`Only ${product.stock} are available.`); return false; }
    setCart((items) => existing
      ? items.map((item) => item.id === product.id ? { ...product, quantity: nextQuantity } : item)
      : [...items, { ...product, quantity }]);
    if (localStorage.getItem("auranest_token")) {
      api("/cart/", { method: "POST", body: JSON.stringify({ product: product.id, quantity: nextQuantity }) }).catch((error) => notify(error.message));
    }
    notify("Added to your bag");
    return true;
  };
  const toggleWish = (product) => {
    const removing = wishlist.includes(product.id);
    setWishlist((items) => removing ? items.filter((id) => id !== product.id) : [...items, product.id]);
    if (localStorage.getItem("auranest_token")) {
      api(`/wishlist/${product.id}/`, { method: removing ? "DELETE" : "POST" })
        .catch((error) => notify(error.message));
    }
  };
  const changeQuantity = (id, delta) => {
    const item = cart.find((entry) => entry.id === id);
    if (!item) return;
    if (item.stock < 1) return notify("This piece is currently out of stock.");
    const quantity = Math.min(item.stock, Math.max(1, item.quantity + delta));
    setCart((items) => items.map((entry) => entry.id === id ? { ...entry, quantity } : entry));
    if (localStorage.getItem("auranest_token")) {
      api(`/cart/items/${id}/`, { method: "PATCH", body: JSON.stringify({ quantity }) }).catch((error) => notify(error.message));
    }
  };
  const removeFromCart = (id) => {
    setCart((items) => items.filter((item) => item.id !== id));
    if (localStorage.getItem("auranest_token")) {
      api(`/cart/items/${id}/`, { method: "DELETE" }).catch((error) => notify(error.message));
    }
  };
  const total = cart.reduce((sum, item) => sum + Number(item.price) * item.quantity, 0);
  const context = { ...store, cart, wishlist, addToCart, toggleWish, changeQuantity, removeFromCart, clearCart, total, notify, refresh: store.refresh };
  return <div className="min-h-screen bg-[var(--paper)] text-[#292a25]">
    <div className="bg-[#394133] px-4 py-2 text-center text-xs tracking-[.15em] text-white sm:text-[13px]">{store.config.announcement}</div>
    <Header config={store.config} products={store.products} searchOpen={searchOpen} setSearchOpen={setSearchOpen} cartCount={cart.reduce((n, item) => n + item.quantity, 0)} wishlistCount={wishlist.length} menuOpen={menuOpen} setMenuOpen={setMenuOpen} />
    {store.apiError && <div className="bg-[#f3e7df] px-5 py-2 text-center text-sm text-[#4A4A4A]">Store API unavailable: {store.apiError} â€” start the Django API to load live catalog content.</div>}
    <main key={location.pathname} className="page-enter">
      <Routes>
        <Route path="/" element={<Home {...context} />} />
        <Route path="/shop" element={<Shop {...context} />} />
        <Route path="/categories" element={<Categories {...context} />} />
        <Route path="/product/:slug" element={<ProductDetail {...context} />} />
        <Route path="/cart" element={<Cart {...context} />} />
        <Route path="/wishlist" element={<WishlistPage {...context} />} />
        <Route path="/checkout" element={<Checkout {...context} />} />
        <Route path="/login" element={<AuthPage />} />
        <Route path="/verify-email" element={<VerifyEmailPage />} />
        <Route path="/reset-password" element={<ResetPasswordPage />} />
        <Route path="/account" element={<AccountPage />} />
        <Route path="/track-order" element={<TrackOrder />} />
        <Route path="/contact" element={<ContactPage config={store.config} />} />
        <Route path="/about" element={<ContentPage endpoint="about" />} />
        <Route path="/privacy" element={<ContentPage endpoint="privacy" />} />
        <Route path="/terms" element={<ContentPage endpoint="terms" />} />
        <Route path="/admin/*" element={<AdminPage {...context} />} />
        <Route path="*" element={<NotFound />} />
      </Routes>
    </main>
    <Footer config={store.config} />
    <AuraNestChat config={store.config} />
    {toast && <div role="status" className="fixed bottom-6 left-1/2 z-50 -translate-x-1/2 rounded-full bg-[#30352c] px-5 py-3 text-sm sm:text-base text-white shadow-xl">{toast}</div>}
    <button onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })} className="fixed bottom-5 right-24 z-30 hidden rounded-full border border-[#D4C3A8] bg-[#f8f6f1]/90 p-3 text-[#4A4A4A] shadow-sm transition hover:bg-white md:block" aria-label="Back to top"><ArrowDown className="h-4 w-4 rotate-180" /></button>
  </div>;
}

function ChatLogo({ config, className = "" }) {
  const [failed, setFailed] = useState(false);
  useEffect(() => setFailed(false), [config.logo_url]);
  return <span className={`aura-chat-logo ${className}`}>
    {config.logo_url && !failed
      ? <img src={config.logo_url} alt="" onError={() => setFailed(true)} />
      : <Sparkles size={16} aria-hidden="true" />}
  </span>;
}

function AuraNestChat({ config }) {
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [messages, setMessages] = useState([{
    id: 1,
    role: "assistant",
    text: "Hi! I’m AuraNest Assistant. Ask me about our products, orders, delivery, or returns.",
  }]);
  const messageEndRef = useRef(null);
  const quickQuestions = ["Delivery time?", "Return policy?", "Best Bestsellers?"];

  useEffect(() => {
    if (open) messageEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, open, sending]);

  const sendMessage = async (value) => {
    const message = value.trim();
    if (!message || sending) return;
    setMessages((items) => [...items, { id: Date.now(), role: "user", text: message }]);
    setInput("");
    setSending(true);
    try {
      const response = await api("/chat/", {
        method: "POST",
        body: JSON.stringify({ message }),
      });
      setMessages((items) => [...items, {
        id: Date.now() + 1,
        role: "assistant",
        text: response.reply,
      }]);
    } catch (error) {
      setMessages((items) => [...items, {
        id: Date.now() + 1,
        role: "assistant",
        text: error.message || "I’m having a little trouble connecting. Please try again soon.",
      }]);
    } finally {
      setSending(false);
    }
  };

  const submit = (event) => {
    event.preventDefault();
    sendMessage(input);
  };

  return <>
    {open && <section className="aura-chat-window" role="dialog" aria-modal="false" aria-labelledby="aura-chat-title">
      <header className="aura-chat-header">
        <ChatLogo config={config} />
        <div className="aura-chat-heading">
          <h2 id="aura-chat-title">AuraNest Assistant</h2>
          <p><span className="aura-chat-online-dot" />Online • Replies instantly</p>
        </div>
        <button type="button" className="aura-chat-close" onClick={() => setOpen(false)} aria-label="Close chat">
          <X size={19} />
        </button>
      </header>
      <div className="aura-chat-messages" role="log" aria-live="polite">
        {messages.map((message) => <div key={message.id} className={`aura-chat-message-row ${message.role === "user" ? "is-user" : "is-assistant"}`}>
          {message.role === "assistant" && <ChatLogo config={config} className="aura-chat-message-logo" />}
          <p className="aura-chat-bubble">{message.text}</p>
        </div>)}
        {sending && <div className="aura-chat-message-row is-assistant">
          <ChatLogo config={config} className="aura-chat-message-logo" />
          <p className="aura-chat-bubble aura-chat-typing">AuraNest is typing…</p>
        </div>}
        <div ref={messageEndRef} />
      </div>
      <div className="aura-chat-quick-questions" aria-label="Quick questions">
        {quickQuestions.map((question) => <button key={question} type="button" disabled={sending} onClick={() => sendMessage(question)}>{question}</button>)}
      </div>
      <form className="aura-chat-composer" onSubmit={submit}>
        <input
          value={input}
          onChange={(event) => setInput(event.target.value)}
          placeholder="Ask about products, delivery..."
          aria-label="Ask AuraNest Assistant"
          maxLength={1000}
          disabled={sending}
        />
        <button type="submit" disabled={sending || !input.trim()} aria-label="Send message">
          <Send size={17} />
        </button>
      </form>
    </section>}
    <button
      type="button"
      className="aura-chat-launcher"
      onClick={() => setOpen((isOpen) => !isOpen)}
      aria-expanded={open}
      aria-label={open ? "Close AuraNest Assistant" : "Ask Aura"}
    >
      <ChatLogo config={config} className="aura-chat-launcher-logo" />
      <span>{open ? "Close chat" : "Ask Aura ✨"}</span>
    </button>
  </>;
}

function Header({ config, products, searchOpen, setSearchOpen, cartCount, wishlistCount, menuOpen, setMenuOpen }) {
  const { pathname } = useLocation();
  const configuredLinks = config.navigation_links?.length
    ? config.navigation_links
    : [{ label: "Shop", url: "/shop" }, { label: "Categories", url: "/categories" }, { label: "Our Story", url: "/about" }];
  const linksWithContact = configuredLinks.some((item) => item.url === "/contact")
    ? configuredLinks.map((item) => item.url === "/contact" ? { ...item, label: "Contact Us" } : item)
    : [...configuredLinks, { label: "Contact Us", url: "/contact" }];
  const nav = [
    { label: "Home", url: "/" },
    ...linksWithContact.filter((item) => item.url !== "/" && item.label?.toLowerCase() !== "home"),
  ];
  const isActive = (url) => url === "/" ? pathname === "/" : pathname === url || pathname.startsWith(`${url}/`);
  const linkClass = (url) => `relative py-2 transition after:absolute after:bottom-0 after:left-0 after:h-px after:bg-[#737b62] after:transition-all ${isActive(url) ? "text-[#59624b] after:w-full" : "after:w-0 hover:text-[#929879] hover:after:w-full"}`;
  return <header className="sticky top-0 z-40 border-b border-[#e9e6de] bg-[#f8f6f1]/95 backdrop-blur-md">
    <div className="mx-auto grid h-[76px] max-w-[1440px] grid-cols-[auto_minmax(0,1fr)_auto] items-center px-5 md:px-10 lg:grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)]">
      <button onClick={() => setMenuOpen(!menuOpen)} className="p-2 lg:hidden" aria-label={menuOpen ? "Close menu" : "Open menu"} aria-expanded={menuOpen}><Menu size={20} /></button>
      <nav aria-label="Main navigation" className="hidden min-w-0 items-center gap-3 text-[10px] uppercase tracking-[.1em] text-[#5b5c54] lg:flex xl:gap-4 xl:text-[11px] 2xl:gap-5 2xl:text-xs">{nav.map((item) => <Link key={item.url} to={item.url} aria-current={isActive(item.url) ? "page" : undefined} className={linkClass(item.url)}>{item.url === "/about" && item.label?.toLowerCase() === "our story" ? "Our Story" : item.label}</Link>)}</nav>
      <Link to="/" className="justify-self-center text-center"><BrandLogo config={config} /><span className="mt-0.5 block text-[10px] uppercase tracking-[.28em] text-[#77776d]">{config.tagline}</span></Link>
      <div className="relative flex items-center gap-2 justify-self-end sm:gap-4">
        <button onClick={() => setSearchOpen((open) => !open)} className="rounded-full p-2 transition hover:bg-[#eceae2]" aria-label="Search" aria-expanded={searchOpen} aria-controls="header-search"><Search size={19} strokeWidth={1.5} /></button>
        <Link to="/wishlist" className="relative hidden p-2 sm:block" aria-label="Wishlist"><Heart size={18} strokeWidth={1.5} />{wishlistCount > 0 && <span className="absolute right-0 top-0 text-[11px]">{wishlistCount}</span>}</Link>
        <Link to="/account" className="hidden p-2 sm:block" aria-label="My account"><span className="text-xs uppercase tracking-widest sm:text-[13px]">Account</span></Link>
        <Link to="/cart" className="relative flex items-center gap-2 p-2" aria-label="Shopping bag"><ShoppingBag size={19} strokeWidth={1.5} /><span className="text-xs uppercase tracking-widest sm:text-[13px]">Bag</span>{cartCount > 0 && <span className="absolute -right-1 -top-1 flex h-[18px] min-w-[18px] items-center justify-center rounded-full bg-[#59624b] px-1 text-[11px] text-white">{cartCount}</span>}</Link>
        {searchOpen && <SearchOverlay products={products} close={() => setSearchOpen(false)} />}
      </div>
    </div>
    {menuOpen && <nav aria-label="Mobile navigation" className="absolute left-0 right-0 top-full border-b border-[#e9e6de] bg-[#f8f6f1] p-5 shadow-lg lg:hidden">{nav.map((item) => <Link onClick={() => setMenuOpen(false)} key={item.url} to={item.url} aria-current={isActive(item.url) ? "page" : undefined} className={`block border-b border-[#e9e6de] py-4 text-sm uppercase tracking-widest ${isActive(item.url) ? "text-[#59624b]" : "text-[#5b5c54]"}`}>{item.url === "/about" && item.label?.toLowerCase() === "our story" ? "Our Story" : item.label}</Link>)}</nav>}
  </header>;
}

function Home({ config, products, categories, loading, addToCart, toggleWish, wishlist }) {
  const featured = products.filter((product) => product.is_featured).slice(0, 4);
  const bestsellers = products.filter((product) => product.is_bestseller).slice(0, 4);
  const newArrivals = products.filter((product) => product.is_new_arrival).slice(0, 4);
  const sections = config.home_sections || [];
  return <div className="page-enter flex flex-col">
    <section className="relative mx-auto max-w-[1440px] px-4 pt-4 sm:px-7 md:px-10 md:pt-7">
      <div className="relative min-h-[570px] overflow-hidden bg-[#d6d2c4] md:min-h-[680px]">
        <StoreImage src={config.hero_image} alt="A calm, sunlit living room with thoughtful natural textures" className="absolute inset-0 h-full w-full object-cover object-center" />
        <div className="absolute inset-0 bg-gradient-to-r from-[#1A1A1A]/60 via-[#24251f]/25 to-transparent" />
        <div className="relative flex min-h-[570px] max-w-[650px] flex-col items-start justify-center px-7 py-20 text-white sm:px-14 md:min-h-[680px] md:px-20">
          <div className="mb-6 flex items-center gap-3 text-xs uppercase tracking-[.22em]"><span className="h-px w-8 bg-white/70" />The slower kind of living</div>
          <h1 className="serif whitespace-pre-line text-[56px] leading-[1.08] sm:text-[76px] md:text-[86px]">{config.hero_title}</h1>
          <p className="mt-6 max-w-[420px] text-base leading-7 text-white/85 sm:text-[17px]">{config.hero_description}</p>
          <Link to={config.hero_link || "/shop"} className="mt-9 inline-flex items-center gap-5 border-b border-white/75 pb-2 text-xs uppercase tracking-[.17em] transition hover:gap-8 sm:text-[13px]">{config.hero_cta}<ArrowRight size={16} /></Link>
        </div>
        <div className="absolute bottom-7 right-8 hidden items-center gap-3 text-[11px] uppercase tracking-[.18em] text-white/90 md:flex"><span>01</span><span className="h-px w-10 bg-white/70" /><span>Living, considered</span></div>
      </div>
    </section>
    {sections.includes("categories") && <section style={{ order: sections.indexOf("categories") + 1 }} className="mx-auto max-w-[1440px] px-5 py-16 sm:px-8 md:px-14 md:py-24">
      <div className="mb-9 flex items-end justify-between"><div><p className="text-xs uppercase tracking-[.2em] text-[#818376]">Find your feeling</p><h2 className="serif mt-3 text-3xl sm:text-[48px]">{config.home_categories_title}</h2></div><Link to="/categories" className="hidden items-center gap-2 text-xs uppercase tracking-widest sm:flex">All categories <ArrowUpRight size={15} /></Link></div>
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4 md:gap-5">      {categories.slice(0, 4).map((category, index) => <Link to={`/shop?category=${encodeURIComponent(category.slug)}`} key={category.id} className={`group relative h-[220px] overflow-hidden bg-[#e6e2d9] sm:h-[300px] ${index === 0 ? "md:col-span-2" : ""}`}><StoreImage src={category.image} alt={category.name} className="h-full w-full object-cover transition duration-700 group-hover:scale-105" /><div className="absolute inset-0 bg-gradient-to-t from-black/50 via-transparent to-transparent" /><div className="absolute bottom-5 left-5 text-white"><span className="category-title">{category.name}</span><span className="ml-3 text-[11px] uppercase tracking-widest opacity-80">Discover</span></div></Link>)}</div>
      {!loading && categories.length === 0 && <div className="border border-dashed border-[#d5d2c9] px-5 py-12 text-center text-base text-[#74756b]">Your curated categories will appear here.</div>}
    </section>}
    {sections.includes("featured") && <section style={{ order: sections.indexOf("featured") + 1 }} className="bg-[#eeece5]">
      <div className="mx-auto max-w-[1440px] px-5 py-16 sm:px-8 md:px-14 md:py-24">
        <div className="mb-8 flex items-end justify-between"><div><p className="text-xs uppercase tracking-[.2em] text-[#818376]">Collected with care</p><h2 className="serif mt-3 text-3xl sm:text-[48px]">{config.home_featured_title}</h2></div><Link to="/shop" className="flex items-center gap-2 text-xs uppercase tracking-widest">Shop all <ArrowUpRight size={15} /></Link></div>
        <ProductGrid products={featured} loading={loading} wishlist={wishlist} toggleWish={toggleWish} addToCart={addToCart} />
      </div>
    </section>}
    {sections.includes("bestsellers") && <section style={{ order: sections.indexOf("bestsellers") + 1 }} className="mx-auto w-full max-w-[1440px] px-5 py-16 sm:px-8 md:px-14 md:py-20"><div className="mb-8 flex items-end justify-between"><div><p className="text-xs uppercase tracking-[.2em] text-[#818376]">Loved, and lived with</p><h2 className="serif mt-3 text-3xl sm:text-[48px]">{config.home_bestsellers_title}</h2></div><Link to="/shop" className="text-xs uppercase tracking-widest">Shop all <ArrowUpRight className="ml-1 inline" size={15} /></Link></div><ProductGrid products={bestsellers} loading={loading} wishlist={wishlist} toggleWish={toggleWish} addToCart={addToCart} /></section>}
    {sections.includes("new_arrivals") && <section style={{ order: sections.indexOf("new_arrivals") + 1 }} className="bg-[#eeece5]"><div className="mx-auto max-w-[1440px] px-5 py-16 sm:px-8 md:px-14 md:py-20"><div className="mb-8"><p className="text-xs uppercase tracking-[.2em] text-[#818376]">New to the nest</p><h2 className="serif mt-3 text-3xl sm:text-[48px]">{config.home_new_arrivals_title}</h2></div><ProductGrid products={newArrivals} loading={loading} wishlist={wishlist} toggleWish={toggleWish} addToCart={addToCart} /></div></section>}
    {sections.includes("offers") && <section style={{ order: sections.indexOf("offers") + 1 }} className="mx-auto grid max-w-[1440px] items-center gap-8 px-5 py-12 sm:px-8 md:grid-cols-2 md:gap-16 md:px-14 md:py-20"><StoreImage src={config.offer_image} alt={config.offer_title} className="h-[300px] w-full object-cover md:h-[420px]" /><div className="max-w-[450px] md:px-8"><p className="text-xs uppercase tracking-[.2em] text-[#818376]">A little home note</p><h2 className="serif mt-4 text-4xl leading-tight sm:text-[48px]">{config.offer_title}</h2><p className="mt-4 text-base leading-7 text-[#707168]">{config.offer_description}</p><Link to={config.offer_link || "/shop"} className="mt-7 inline-flex items-center gap-4 border-b border-[#737761] pb-2 text-xs uppercase tracking-[.17em]">{config.offer_cta}<ArrowRight size={15} /></Link></div></section>}
    {sections.includes("story") && <section style={{ order: sections.indexOf("story") + 1 }} className="mx-auto grid max-w-[1440px] items-center gap-8 px-5 py-16 sm:px-8 md:grid-cols-2 md:gap-16 md:px-14 md:py-24">
      <div className="image-zoom overflow-hidden"><StoreImage className="h-[370px] w-full object-cover md:h-[500px]" src={config.home_story_image} alt={config.home_story_title} /></div>
      <div className="max-w-[470px] md:px-8"><Sparkles size={18} className="text-[#909779]" /><p className="mt-6 text-xs uppercase tracking-[.2em] text-[#818376]">Less, but more meaningful</p><h2 className="serif mt-4 text-[44px] leading-tight sm:text-[56px]">{config.home_story_title}</h2><p className="mt-5 text-base leading-7 text-[#6e6f66]">{config.home_story_description}</p><Link to="/about" className="mt-8 inline-flex items-center gap-4 border-b border-[#737761] pb-2 text-xs uppercase tracking-[.17em]">Get to know us <ArrowRight size={15} /></Link></div>
    </section>}
    {sections.includes("benefits") && <section style={{ order: sections.indexOf("benefits") + 1 }} className="border-y border-[#e7e4dc] bg-[#f2f0e9]"><div className="mx-auto grid max-w-[1440px] gap-8 px-5 py-9 sm:grid-cols-3 sm:px-8 md:px-14">{(config.home_benefits || []).map((benefit, index) => { const Icon = [Truck, Check, Heart][index % 3]; return <div key={benefit.title} className="flex items-center gap-4"><Icon size={20} strokeWidth={1.3} className="text-[#737b62]" /><div><p className="text-sm">{benefit.title}</p><p className="mt-1 text-xs text-[#818176]">{benefit.caption}</p></div></div>; })}</div></section>}
  </div>;
}

function ProductGrid({ products, loading, wishlist, toggleWish, addToCart }) {
  if (loading) return <div className="grid grid-cols-2 gap-4 md:grid-cols-4">{[1, 2, 3, 4].map((n) => <div key={n} className="aspect-[.78] animate-pulse bg-[#e5e2d9]" />)}</div>;
  if (!products.length) return <p className="border border-dashed border-[#d5d2c9] px-4 py-12 text-center text-base text-[#74756b]">New pieces are finding their way here. Check back soon.</p>;
  return <div className="grid grid-cols-2 gap-x-3 gap-y-8 md:grid-cols-4 md:gap-x-5 md:gap-y-12">{products.map((product) => <ProductCard key={product.id} product={product} saved={wishlist.includes(product.id)} onWish={() => toggleWish(product)} onAdd={() => addToCart(product)} />)}</div>;
}

function ProductCard({ product, saved, onWish, onAdd }) {
  const isDiscounted = product.compare_at_price && Number(product.compare_at_price) > Number(product.price);
  return <article className="product-card group min-w-0">
    <div className="image-zoom relative aspect-[.78] overflow-hidden bg-[#FFFFFF]">
      <Link to={`/product/${product.slug}`}><StoreImage src={product.image} alt={product.name} className="h-full w-full object-cover" /></Link>
      {product.badge && <span className="absolute left-3 top-3 bg-[#f8f6f1] px-2.5 py-1 text-[10px] uppercase tracking-[.13em]">{product.badge}</span>}
      {isDiscounted && <span className="absolute bottom-3 left-3 bg-[#59624b] px-2.5 py-1 text-[11px] text-white">Offer</span>}
      <button onClick={onWish} aria-label={saved ? "Remove from wishlist" : "Add to wishlist"} className="absolute right-3 top-3 rounded-full bg-[#f8f6f1]/90 p-2 transition hover:bg-white"><Heart size={15} className={`transition-colors duration-300 ${saved ? "fill-[#E8C87E] text-[#E8C87E]" : "hover:fill-[#C9A227] hover:text-[#C9A227]"}`} strokeWidth={1.4} /></button>
      <button onClick={onAdd} disabled={product.stock === 0} className="absolute bottom-0 left-0 right-0 translate-y-full bg-[#59624b] py-3 text-[11px] uppercase tracking-[.16em] text-white transition-[background-color,transform,box-shadow] duration-300 ease-in-out hover:-translate-y-px hover:bg-[#C9A227] hover:text-white hover:shadow-[0_6px_15px_rgba(0,0,0,0.15)] group-hover:translate-y-0 disabled:cursor-not-allowed">Add to bag</button>
    </div>
    <div className="flex items-start justify-between gap-2 pt-3"><div className="min-w-0"><Link to={`/product/${product.slug}`} className="block truncate text-sm sm:text-base">{product.name}</Link><p className="mt-1 text-xs text-[#7b7b71]">{product.category_name || "Thoughtful living"}</p></div><span className="flex flex-col items-end whitespace-nowrap text-sm sm:text-base hover:text-[#C9A227] transition-colors duration-300">{money(product.price)}{isDiscounted && <s className="mt-1 text-xs text-[#85857c]">{money(product.compare_at_price)}</s>}</span></div>
  </article>;
}

function Shop({ products, loading, wishlist, toggleWish, addToCart, categories }) {
  const route = useLocation();
  const [query, setQuery] = useState(new URLSearchParams(route.search).get("q") || "");
  const [category, setCategory] = useState(new URLSearchParams(route.search).get("category") || "");
  const [minPrice, setMinPrice] = useState("");
  const [maxPrice, setMaxPrice] = useState("");
  const [sort, setSort] = useState("featured");
  useEffect(() => {
    const params = new URLSearchParams(route.search);
    setQuery(params.get("q") || "");
    setCategory(params.get("category") || "");
  }, [route.search]);
  const invalidRange = minPrice !== "" && maxPrice !== "" && Number(minPrice) > Number(maxPrice);
  const filtered = useMemo(() => products
    .filter((product) => (!query || `${product.name} ${product.description}`.toLowerCase().includes(query.toLowerCase()))
      && (!category || product.category_slug === category)
      && (minPrice === "" || Number(product.price) >= Number(minPrice))
      && (maxPrice === "" || Number(product.price) <= Number(maxPrice)))
    .sort((a, b) => sort === "price-low" ? Number(a.price) - Number(b.price)
      : sort === "price-high" ? Number(b.price) - Number(a.price)
        : sort === "name" ? a.name.localeCompare(b.name)
          : sort === "newest" ? new Date(b.created_at) - new Date(a.created_at)
            : Number(b.is_featured) - Number(a.is_featured)),
  [products, query, category, minPrice, maxPrice, sort]);
  return <div className="mx-auto min-h-[65vh] max-w-[1440px] px-5 py-12 sm:px-8 md:px-14 md:py-20">
    <p className="text-[10px] uppercase tracking-[.2em] text-[#818376]">A considered collection</p><h1 className="serif mt-3 text-5xl">The shop</h1><p className="mt-3 max-w-lg text-sm leading-6 text-[#73736a]">Find the pieces that make your place feel a little more like you.</p>
    <div className="mt-10 grid gap-3 border-y border-[#e6e3db] py-4 sm:grid-cols-2 lg:grid-cols-[minmax(220px,1fr)_minmax(150px,.8fr)_minmax(140px,.7fr)_minmax(140px,.7fr)_minmax(150px,.7fr)]">
      <label className="text-[9px] uppercase tracking-widest text-[#77776d]">Search<input type="search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Name or description" className="mt-2 w-full border border-[#dedbd2] bg-transparent px-3 py-3 text-xs normal-case tracking-normal" /></label>
      <label className="text-[9px] uppercase tracking-widest text-[#77776d]">Category<select value={category} onChange={(event) => setCategory(event.target.value)} className="mt-2 w-full border border-[#dedbd2] bg-transparent px-3 py-3 text-xs normal-case tracking-normal"><option value="">All categories</option>{categories.map((item) => <option key={item.id} value={item.slug}>{item.name}</option>)}</select></label>
      <label className="text-[9px] uppercase tracking-widest text-[#77776d]">Minimum price<input type="number" min="0" value={minPrice} onChange={(event) => setMinPrice(event.target.value)} placeholder="â‚¹0" className="mt-2 w-full border border-[#dedbd2] bg-transparent px-3 py-3 text-xs normal-case tracking-normal" /></label>
      <label className="text-[9px] uppercase tracking-widest text-[#77776d]">Maximum price<input type="number" min="0" value={maxPrice} onChange={(event) => setMaxPrice(event.target.value)} placeholder="No limit" className="mt-2 w-full border border-[#dedbd2] bg-transparent px-3 py-3 text-xs normal-case tracking-normal" /></label>
      <label className="text-[9px] uppercase tracking-widest text-[#77776d]">Sort by<select value={sort} onChange={(event) => setSort(event.target.value)} className="mt-2 w-full border border-[#dedbd2] bg-transparent px-3 py-3 text-xs normal-case tracking-normal"><option value="featured">Featured</option><option value="price-low">Price: low to high</option><option value="price-high">Price: high to low</option><option value="newest">Newest</option><option value="name">Name</option></select></label>
    </div>
    {invalidRange && <p role="alert" className="mt-4 text-sm text-[#4A4A4A]">Minimum price must not exceed maximum price.</p>}
    <p className="my-5 text-[10px] text-[#77776d]">{loading ? "Finding your piecesâ€¦" : `${filtered.length} pieces`}</p>
    <ProductGrid products={invalidRange ? [] : filtered} loading={loading} wishlist={wishlist} toggleWish={toggleWish} addToCart={addToCart} />
  </div>;
}

function Categories({ categories, loading }) {
  return <div className="mx-auto max-w-[1440px] px-5 py-14 sm:px-8 md:px-14 md:py-20"><p className="text-[10px] uppercase tracking-[.2em] text-[#818376]">Room for a little discovery</p><h1 className="serif mt-3 text-5xl">Shop by feeling</h1>{loading && <p className="mt-10 animate-pulse text-sm text-[#77776d]">Gathering the collectionsâ€¦</p>}<div className="mt-10 grid grid-cols-1 gap-4 sm:grid-cols-2 md:grid-cols-3">{categories.map((category) => <Link to={`/shop?category=${category.slug}`} key={category.id} className="group relative h-[360px] overflow-hidden bg-[#e6e2d9]"><StoreImage src={category.image} alt={category.name} className="h-full w-full object-cover transition duration-700 group-hover:scale-105" /><div className="absolute inset-0 bg-gradient-to-t from-black/55 to-transparent" /><div className="absolute bottom-6 left-6 text-white"><h2 className="serif text-3xl">{category.name}</h2><p className="mt-2 text-[10px] uppercase tracking-widest">Explore collection <ArrowRight className="ml-2 inline" size={14} /></p></div></Link>)}</div>{!loading && categories.length === 0 && <p className="mt-10 text-sm text-[#77776d]">Categories are being curated. Please come back soon.</p>}</div>;
}

function ProductDetail({ products, loading, apiError, addToCart, toggleWish, wishlist }) {
  const { slug } = useParams();
  const navigate = useNavigate();
  const product = products.find((item) => item.slug === slug);
  const [quantity, setQuantity] = useState(1);
  const [reviews, setReviews] = useState([]);
  const [reviewsError, setReviewsError] = useState("");
  const [reviewMessage, setReviewMessage] = useState("");
  const [reviewBusy, setReviewBusy] = useState(false);
  useEffect(() => {
    let active = true;
    setReviewsError("");
    api(`/products/${slug}/reviews/`)
      .then((result) => { if (active) setReviews(result); })
      .catch((error) => { if (active) setReviewsError(error.message); });
    return () => { active = false; };
  }, [slug]);
  const submitReview = async (event) => {
    event.preventDefault();
    if (!localStorage.getItem("auranest_token")) return navigate("/login");
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    setReviewBusy(true);
    setReviewMessage("");
    setReviewsError("");
    try {
      await api(`/products/${slug}/reviews/`, { method: "POST", body: JSON.stringify({ rating: Number(form.get("rating")), title: form.get("title"), body: form.get("body") }) });
      setReviews(await api(`/products/${slug}/reviews/`));
      setReviewMessage("Thank you for sharing your experience.");
      formElement.reset();
    } catch (error) {
      setReviewsError(error.message);
    } finally {
      setReviewBusy(false);
    }
  };
  if (!product && loading) return <div className="mx-auto min-h-[50vh] max-w-5xl animate-pulse px-5 py-24 text-center text-sm text-[#77776d]">Finding your pieceâ€¦</div>;
  if (!product) return <div className="mx-auto min-h-[50vh] max-w-5xl px-5 py-24 text-center"><h1 className="serif text-4xl">{apiError ? "The collection is unavailable." : "A piece not found"}</h1><p className="mt-3 text-sm text-[#77776d]">{apiError || "This piece may have found another home."}</p><Link to="/shop" className="mt-6 inline-block border-b border-[#6b705c] pb-1 text-sm">Back to the shop</Link></div>;
  const buyNow = () => { if (addToCart(product, quantity)) navigate("/checkout"); };
  return <div className="mx-auto max-w-[1300px] px-5 py-8 sm:px-8 md:px-14 md:py-14">
    <Link to="/shop" className="mb-6 inline-flex items-center gap-2 text-[10px] uppercase tracking-widest text-[#77776d]"><ArrowLeft size={14} /> Back to shop</Link>
    <div className="grid gap-8 md:grid-cols-2 md:gap-16">
      <div className="image-zoom overflow-hidden bg-[#e8e5dd]"><StoreImage src={product.image} alt={product.name} className="h-[460px] w-full object-cover sm:h-[660px]" /></div>
      <div className="py-5 md:py-14">
        <p className="text-[10px] uppercase tracking-[.2em] text-[#818376]">{product.category_name || "AuraNest collection"}</p>
        <h1 className="serif mt-3 text-4xl sm:text-5xl">{product.name}</h1>
        <div className="mt-4 flex items-center gap-2 text-sm"><RatingStars rating={product.average_rating} /><span>{product.average_rating ? `${product.average_rating} / 5 Â· ${product.review_count} ${product.review_count === 1 ? "review" : "reviews"}` : "No reviews yet"}</span></div>
        <p className="mt-5 text-lg">{money(product.price)}</p>
        {product.compare_at_price && Number(product.compare_at_price) > Number(product.price) && <p className="mt-1 text-sm text-[#77776d]"><s>{money(product.compare_at_price)}</s></p>}
        <p className="mt-7 max-w-md text-sm leading-7 text-[#707168]">{product.description}</p>
        <p className="mt-5 text-xs text-[#73776a]">{product.stock > 0 ? `${product.stock} in stock` : "Currently unavailable"}</p>
        <div className="mt-8 flex flex-wrap items-center gap-3">
          <div className="flex items-center border border-[#D4C3A8]"><button onClick={() => setQuantity(Math.max(1, quantity - 1))} className="p-3" aria-label="Decrease quantity"><Minus size={13} /></button><span className="w-8 text-center text-xs">{quantity}</span><button onClick={() => setQuantity(Math.min(product.stock || 1, quantity + 1))} disabled={quantity >= product.stock} className="p-3 disabled:opacity-40" aria-label="Increase quantity"><Plus size={13} /></button></div>
          <button onClick={() => addToCart(product, quantity)} disabled={!product.stock} className="flex-1 bg-[#59624b] px-5 py-4 text-[10px] uppercase tracking-[.16em] text-white transition hover:bg-[#424a38] disabled:opacity-50">Add to bag â€” {money(product.price * quantity)}</button>
          <button onClick={buyNow} disabled={!product.stock} className="flex-1 border border-[#59624b] px-5 py-4 text-[10px] uppercase tracking-[.16em] disabled:opacity-50">Buy now</button>
          <button onClick={() => toggleWish(product)} aria-label={wishlist.includes(product.id) ? "Remove from wishlist" : "Add to wishlist"} className="border border-[#D4C3A8] p-4"><Heart size={17} className={wishlist.includes(product.id) ? "fill-[#E8C87E] text-[#E8C87E]" : ""} /></button>
        </div>
        <div className="mt-10 border-t border-[#e6e3db] pt-5 text-xs leading-6 text-[#73736a]"><p>Thoughtful design, made to be part of your everyday.</p><p className="mt-2">Delivery is calculated at checkout.</p></div>
      </div>
    </div>
    <section className="mt-16 border-t border-[#e6e3db] pt-10">
      <h2 className="serif text-3xl">Customer notes</h2>
      {reviewsError && <p role="alert" className="mt-4 text-sm text-[#4A4A4A]">{reviewsError}</p>}
      {reviews.length ? <div className="mt-5 space-y-3">{reviews.map((review) => <article key={review.id} className="border-b border-[#e6e3db] py-4"><div className="flex flex-wrap items-center justify-between gap-2"><p className="text-sm">{review.reviewer}{review.title && ` Â· ${review.title}`}</p><RatingStars rating={review.rating} /></div><p className="mt-2 text-sm leading-6 text-[#707168]">{review.body}</p></article>)}</div> : <p className="mt-4 text-sm text-[#77776d]">Reviews from verified customers will appear here.</p>}
      <form onSubmit={submitReview} className="mt-7 grid gap-3 bg-[#f3f1ea] p-5 sm:grid-cols-2">
        <label className="text-[9px] uppercase tracking-widest">Your rating<select name="rating" defaultValue="5" className="mt-2 w-full border border-[#dedbd2] bg-transparent p-3 text-sm normal-case tracking-normal">{[5, 4, 3, 2, 1].map((rating) => <option key={rating} value={rating}>{rating} out of 5</option>)}</select></label>
        <label className="text-[9px] uppercase tracking-widest">Headline<input name="title" maxLength="120" className="mt-2 w-full border border-[#dedbd2] bg-transparent p-3 text-sm normal-case tracking-normal" /></label>
        <label className="text-[9px] uppercase tracking-widest sm:col-span-2">Your note<textarea name="body" maxLength="2000" rows="3" className="mt-2 w-full border border-[#dedbd2] bg-transparent p-3 text-sm normal-case tracking-normal" /></label>
        <div className="flex items-center justify-between gap-3 sm:col-span-2"><button disabled={reviewBusy} className="bg-[#59624b] px-6 py-3 text-[10px] uppercase tracking-widest text-white disabled:opacity-50">{reviewBusy ? "Sendingâ€¦" : "Share a review"}</button>{reviewMessage && <p role="status" className="text-sm text-[#59624b]">{reviewMessage}</p>}</div>
      </form>
    </section>
  </div>;
}

function RatingStars({ rating }) {
  const value = Number(rating || 0);
  return <span aria-label={value ? `${value} out of 5 stars` : "No rating yet"} className="inline-flex gap-0.5 text-[#E8C87E]">{[1, 2, 3, 4, 5].map((star) => <Star key={star} size={13} fill={star <= Math.round(value) ? "currentColor" : "none"} strokeWidth={1.4} />)}</span>;
}

function Cart({ cart, changeQuantity, removeFromCart, total, config }) {
  const shipping = total >= Number(config.free_shipping_threshold) ? 0 : Number(config.delivery_fee);
  return <div className="mx-auto min-h-[65vh] max-w-[1100px] px-5 py-12 sm:px-8 md:py-20"><p className="text-[10px] uppercase tracking-[.2em] text-[#818376]">Your considered choices</p><h1 className="serif mt-3 text-5xl">Shopping bag</h1>{cart.length ? <div className="mt-10 grid gap-12 md:grid-cols-[1fr_330px]"><div>{cart.map((item) => <div key={item.id} className="flex gap-4 border-t border-[#e5e2da] py-5"><Link to={`/product/${item.slug}`} className="h-28 w-24 flex-shrink-0 bg-[#e9e6de]"><StoreImage src={item.image} className="h-full w-full object-cover" alt={item.name} /></Link><div className="flex flex-1 flex-col justify-between sm:flex-row"><div><Link to={`/product/${item.slug}`} className="text-sm">{item.name}</Link><p className="mt-2 text-xs text-[#77776d]">{money(item.price)}</p><p className="mt-1 text-[10px] text-[#77776d]">{item.stock ? `${item.stock} available` : "Currently unavailable"}</p></div><div className="mt-4 flex items-center gap-3 sm:mt-0"><button onClick={() => changeQuantity(item.id, -1)} disabled={item.quantity <= 1} className="border border-[#D4C3A8] p-2 disabled:opacity-40" aria-label={`Decrease ${item.name} quantity`}><Minus size={12} /></button><span className="text-xs">{item.quantity}</span><button onClick={() => changeQuantity(item.id, 1)} disabled={item.quantity >= item.stock} className="border border-[#D4C3A8] p-2 disabled:opacity-40" aria-label={`Increase ${item.name} quantity`}><Plus size={12} /></button><button onClick={() => removeFromCart(item.id)} className="ml-2 text-[10px] underline">Remove</button></div><p className="mt-4 text-sm sm:mt-0">{money(item.price * item.quantity)}</p></div></div>)}</div><aside className="h-fit bg-[#eeece5] p-6"><h2 className="serif text-2xl">A little summary</h2><div className="mt-6 flex justify-between border-b border-[#d9d6cd] pb-4 text-sm"><span>Subtotal</span><span>{money(total)}</span></div><div className="mt-4 flex justify-between text-sm"><span>Delivery</span><span>{shipping ? money(shipping) : "Complimentary"}</span></div><div className="mt-4 flex justify-between border-t border-[#d9d6cd] pt-4 text-sm"><span>Estimated total</span><span>{money(total + shipping)}</span></div><p className="mt-4 text-[10px] leading-5 text-[#77776d]">Final delivery and coupon discounts are calculated at checkout.</p><Link to="/checkout" className="mt-6 block bg-[#59624b] py-4 text-center text-[10px] uppercase tracking-[.16em] text-white hover:bg-[#424a38]">Continue to checkout</Link><Link to="/shop" className="mt-4 block text-center text-[10px] uppercase tracking-widest">Continue exploring</Link></aside></div> : <div className="mt-10 border-y border-[#e5e2da] py-16 text-center"><ShoppingBag className="mx-auto text-[#8d907e]" size={28} /><p className="serif mt-5 text-2xl">Your bag is taking a quiet moment.</p><Link to="/shop" className="mt-6 inline-block border-b border-[#59624b] pb-1 text-xs uppercase tracking-widest">Find something lovely</Link></div>}</div>;
}

function WishlistPage({ products, loading, wishlist, toggleWish, addToCart }) {
  const savedProducts = products.filter((product) => wishlist.includes(product.id));
  return <div className="mx-auto min-h-[60vh] max-w-[1440px] px-5 py-14 sm:px-8 md:px-14 md:py-20"><div className="flex flex-wrap items-center justify-between gap-4"><div><p className="text-[10px] uppercase tracking-[.2em] text-[#818376]">Kept close</p><h1 className="serif mt-3 text-5xl">Your wishlist</h1></div><BackToShop /></div><div className="mt-9"><ProductGrid products={savedProducts} loading={loading} wishlist={wishlist} toggleWish={toggleWish} addToCart={addToCart} /></div>{!loading && !savedProducts.length && <div className="mt-7 border-y border-[#e5e2da] py-12 text-center"><p className="serif text-2xl">A few favourites, waiting for you.</p><Link to="/shop" className="mt-5 inline-block border-b border-[#59624b] pb-1 text-[10px] uppercase tracking-widest">Explore the shop</Link></div>}</div>;
}

function Checkout({ cart, total, notify, clearCart, config }) {
  const [paymentMethod, setPaymentMethod] = useState("cod");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [couponCode, setCouponCode] = useState("");
  const [coupon, setCoupon] = useState(null);
  const [couponMessage, setCouponMessage] = useState("");
  const [addresses, setAddresses] = useState([]);
  const [selectedAddressId, setSelectedAddressId] = useState("");
  const user = (() => { try { return JSON.parse(localStorage.getItem("auranest_user") || "null"); } catch { return null; } })();
  const [address, setAddress] = useState({ name: user?.first_name || "", email: user?.email || "", phone: "", address: "", city: "", postal: "" });
  const [saveAddress, setSaveAddress] = useState(false);
  const [razorpayLoaded, setRazorpayLoaded] = useState(Boolean(window.Razorpay));
  const checkoutKey = useRef(sessionStorage.getItem("auranest_checkout_key") || crypto.randomUUID());
  useEffect(() => { sessionStorage.setItem("auranest_checkout_key", checkoutKey.current); }, []);
  useEffect(() => {
    if (!localStorage.getItem("auranest_token")) return;
    api("/addresses/").then((savedAddresses) => {
      setAddresses(savedAddresses);
      const preferred = savedAddresses.find((item) => item.is_default);
      if (preferred) {
        setSelectedAddressId(String(preferred.id));
        setAddress((current) => ({ ...current, name: preferred.full_name, phone: preferred.phone, address: preferred.address, city: preferred.city, postal: preferred.postal_code }));
      }
    }).catch((error) => setMessage(error.message));
  }, []);
  const applyCoupon = async () => {
    if (!couponCode.trim()) return setCouponMessage("Enter a coupon code first.");
    try {
      const result = await api("/coupons/validate/", { method: "POST", body: JSON.stringify({ code: couponCode, subtotal: total }) });
      setCoupon(result); setCouponMessage(`${result.code} applied.`);
    } catch (error) { setCoupon(null); setCouponMessage(error.message); }
  };
  const newCheckoutKey = () => {
    checkoutKey.current = crypto.randomUUID();
    sessionStorage.setItem("auranest_checkout_key", checkoutKey.current);
  };
  const failOrder = async (order, reason, razorpayOrderId = "", idempotencyKey = checkoutKey.current) => {
    await api(`/payments/${order.id}/failure/`, { method: "POST", body: JSON.stringify({ idempotency_key: idempotencyKey, reason, razorpay_order_id: razorpayOrderId }) });
    newCheckoutKey();
  };
  const submit = async (event) => {
    event.preventDefault();
    if (!cart.length) return setMessage("Your bag is empty.");
    if (paymentMethod === "razorpay" && (!razorpayLoaded || !window.Razorpay)) return setMessage("Razorpay checkout did not load. Please try Cash on Delivery.");
    setBusy(true); setMessage("");
    let order = null;
    const orderCheckoutKey = checkoutKey.current;
    try {
      if (saveAddress && localStorage.getItem("auranest_token") && !selectedAddressId) {
        const saved = await api("/addresses/", { method: "POST", body: JSON.stringify({ label: "Home", full_name: address.name, phone: address.phone, address: address.address, city: address.city, postal_code: address.postal, is_default: addresses.length === 0 }) });
        setAddresses((items) => [...items, saved]);
        setSelectedAddressId(String(saved.id));
      }
      order = await api("/orders/", { method: "POST", body: JSON.stringify({ idempotency_key: orderCheckoutKey, items: cart.map((item) => ({ product: item.id, quantity: item.quantity })), full_name: address.name, email: address.email, phone: address.phone, address: address.address, city: address.city, postal_code: address.postal, payment_method: paymentMethod, coupon_code: coupon?.code || "" }) });
      if (paymentMethod === "razorpay") {
        let payment;
        try {
          payment = await api(`/payments/${order.id}/create/`, { method: "POST", body: JSON.stringify({ idempotency_key: orderCheckoutKey }) });
        } catch (error) {
          await failOrder(order, "failed", "", orderCheckoutKey);
          throw error;
        }
        if (!window.Razorpay) throw new Error("Razorpay checkout did not load. Please try Cash on Delivery.");
        let verificationStarted = false;
        const checkout = new window.Razorpay({
          key: payment.key, amount: payment.amount, currency: payment.currency, order_id: payment.razorpay_order_id,
          name: config.site_name, description: `Order ${order.order_number}`,
          handler: async (result) => {
            verificationStarted = true;
            try {
              await api(`/payments/${order.id}/verify/`, { method: "POST", body: JSON.stringify({ ...result, idempotency_key: orderCheckoutKey }) });
              sessionStorage.removeItem("auranest_checkout_key");
              clearCart();
              location.assign(`/account?order=${order.order_number}`);
            } catch (error) {
              setMessage(error.message);
              setBusy(false);
            }
          },
          modal: {
            ondismiss: async () => {
              if (verificationStarted) return;
              try { await failOrder(order, "cancelled", payment.razorpay_order_id, orderCheckoutKey); setMessage("Payment cancelled. Your bag is still here."); }
              catch (error) { setMessage(error.message); }
              finally { setBusy(false); }
            },
          },
        });
        checkout.on("payment.failed", async (failure) => {
          try { await failOrder(order, "failed", failure.error?.metadata?.order_id || payment.razorpay_order_id, orderCheckoutKey); setMessage("Payment was not completed. Your bag is still here."); }
          catch (error) { setMessage(error.message); }
          finally { setBusy(false); }
        });
        checkout.open();
      } else {
        sessionStorage.removeItem("auranest_checkout_key");
        clearCart();
        notify("Order placed â€” thank you.");
        location.assign(`/account?order=${order.order_number}`);
      }
    } catch (error) {
      if (order && paymentMethod === "razorpay") {
        try { await failOrder(order, "failed", order.razorpay_order_id, orderCheckoutKey); } catch (failureError) { setMessage(`${error.message} ${failureError.message}`); }
      }
      setMessage((current) => current || error.message);
      setBusy(false);
    }
  };
  useEffect(() => {
    const script = document.createElement("script");
    script.src = "https://checkout.razorpay.com/v1/checkout.js";
    script.async = true;
    script.onload = () => setRazorpayLoaded(true);
    script.onerror = () => setRazorpayLoaded(false);
    document.body.appendChild(script);
    return () => script.remove();
  }, []);
  const selectAddress = (id) => {
    setSelectedAddressId(id);
    const saved = addresses.find((item) => String(item.id) === id);
    if (saved) setAddress((current) => ({ ...current, name: saved.full_name, phone: saved.phone, address: saved.address, city: saved.city, postal: saved.postal_code }));
  };
  const deliveryFee = total - Number(coupon?.discount_amount || 0) >= Number(config.free_shipping_threshold) ? 0 : Number(config.delivery_fee);
  const finalTotal = coupon?.total ?? total + deliveryFee;
  const fields = [["name", "Full name", "text"], ["email", "Email address", "email"], ["phone", "Phone number", "tel"], ["address", "Street address", "text"], ["city", "City", "text"], ["postal", "PIN code", "text"]];
  if (!cart.length) return <div className="mx-auto min-h-[55vh] max-w-3xl px-5 py-20 text-center"><h1 className="serif text-4xl">Your bag is empty.</h1><Link to="/shop" className="mt-6 inline-block border-b border-[#59624b] pb-1 text-xs uppercase tracking-widest">Explore the shop</Link></div>;
  return <div className="mx-auto max-w-[1100px] px-5 py-12 sm:px-8 md:py-20">
    <p className="text-[10px] uppercase tracking-[.2em] text-[#818376]">Almost home</p><h1 className="serif mt-3 text-5xl">Checkout</h1>
    <form onSubmit={submit} className="mt-10 grid gap-10 md:grid-cols-[1fr_350px]">
      <div className="space-y-5">
        <h2 className="serif text-2xl">Delivery details</h2>
        {addresses.length > 0 && <label className="block text-[10px] uppercase tracking-widest text-[#77776d]">Use a saved address<select value={selectedAddressId} onChange={(event) => selectAddress(event.target.value)} className="mt-2 w-full border border-[#dedbd2] bg-transparent px-3 py-3 text-sm normal-case tracking-normal"><option value="">Enter a new address</option>{addresses.map((saved) => <option key={saved.id} value={saved.id}>{saved.label} Â· {saved.full_name}, {saved.city}</option>)}</select></label>}
        <div className="grid gap-4 sm:grid-cols-2">{fields.map(([name, label, type]) => <label key={name} className={`${name === "address" ? "sm:col-span-2" : ""} text-[10px] uppercase tracking-widest text-[#77776d]`}>{label}<input required name={name} type={type} value={address[name] || ""} onChange={(event) => setAddress((current) => ({ ...current, [name]: event.target.value }))} className="mt-2 w-full border border-[#dedbd2] bg-transparent px-3 py-3 text-sm normal-case tracking-normal outline-none focus:border-[#59624b]" /></label>)}</div>
        {localStorage.getItem("auranest_token") ? <label className="flex items-center gap-2 text-xs"><input type="checkbox" checked={saveAddress} onChange={(event) => setSaveAddress(event.target.checked)} />Save this address to my account</label> : <p className="text-xs text-[#77776d]"><Link to="/login" className="underline">Sign in</Link> to save addresses for next time.</p>}
        <h2 className="serif pt-4 text-2xl">Payment</h2>
        {[["cod", "Cash on Delivery"], ["razorpay", "Pay securely with Razorpay"]].map(([value, label]) => <label key={value} className="flex cursor-pointer items-center gap-3 border border-[#dedbd2] p-4 text-xs"><input type="radio" name="payment" checked={paymentMethod === value} onChange={() => setPaymentMethod(value)} />{label}</label>)}
        {paymentMethod === "razorpay" && !razorpayLoaded && <p className="text-xs text-[#77776d]">Secure checkout is loadingâ€¦</p>}
        {message && <p role="alert" className="text-sm text-[#4A4A4A]">{message}</p>}
        <button disabled={busy} className="bg-[#59624b] px-8 py-4 text-[10px] uppercase tracking-[.16em] text-white hover:bg-[#424a38] disabled:opacity-50">{busy ? "Placing your orderâ€¦" : paymentMethod === "cod" ? "Place your order" : "Continue to secure payment"}</button>
      </div>
      <aside className="h-fit bg-[#eeece5] p-6"><h2 className="serif text-2xl">Your order</h2>{cart.map((item) => <div key={item.id} className="flex justify-between gap-3 border-b border-[#d9d6cd] py-4 text-xs"><span>{item.name} Ã— {item.quantity}</span><span>{money(item.price * item.quantity)}</span></div>)}
        <div className="mt-5 flex gap-2"><input value={couponCode} onChange={(event) => setCouponCode(event.target.value)} placeholder="Coupon code" className="min-w-0 flex-1 border border-[#d9d6cd] bg-transparent px-3 py-3 text-xs" /><button type="button" onClick={applyCoupon} className="border border-[#59624b] px-3 text-[9px] uppercase tracking-widest">Apply</button></div>
        {couponMessage && <p role="status" className="mt-2 text-[10px] text-[#59624b]">{couponMessage}</p>}
        <div className="mt-5 space-y-3 border-t border-[#d9d6cd] pt-4 text-xs"><div className="flex justify-between"><span>Subtotal</span><span>{money(total)}</span></div>{coupon && <div className="flex justify-between"><span>Discount ({coupon.code})</span><span>âˆ’{money(coupon.discount_amount)}</span></div>}<div className="flex justify-between"><span>Delivery</span><span>{deliveryFee ? money(deliveryFee) : "Complimentary"}</span></div><div className="flex justify-between border-t border-[#d9d6cd] pt-3 text-sm"><span>Total</span><span>{money(finalTotal)}</span></div></div>
      </aside>
    </form>
  </div>;
}

function AuthPage() {
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [resendMessage, setResendMessage] = useState("");
  const [resending, setResending] = useState(false);
  const submit = async (event) => {
    event.preventDefault();
    setError("");
    setSuccess("");
    setResendMessage("");
    const form = new FormData(event.currentTarget);
    try {
      if (mode === "reset") {
        await api("/auth/password-reset/", { method: "POST", body: JSON.stringify({ email }) });
        setSuccess("If that address is registered, a reset link is on its way.");
        return;
      }
      const path = mode === "register" ? "/auth/register/" : "/auth/login/";
      const data = await api(path, {
        method: "POST",
        body: JSON.stringify({ email, password: form.get("password"), first_name: form.get("name") || "" }),
      });
      if (mode === "register") {
        setSuccess(data.detail || "Please check your email to verify your account.");
        return;
      }
      localStorage.setItem("auranest_token", data.access);
      localStorage.setItem("auranest_refresh", data.refresh);
      localStorage.setItem("auranest_user", JSON.stringify(data.user));
      location.assign("/account");
    } catch (requestError) {
      setError(requestError.message);
    }
  };
  const resendVerification = async () => {
    setResending(true);
    setResendMessage("");
    setError("");
    try {
      const result = await api("/resend-verification/", {
        method: "POST",
        body: JSON.stringify({ email }),
      });
      setResendMessage(result.detail);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setResending(false);
    }
  };
  const changeMode = (nextMode) => {
    setMode(nextMode);
    setError("");
    setSuccess("");
    setResendMessage("");
  };
  const title = mode === "register" ? "Make yourself at home." : mode === "reset" ? "A fresh start." : "Welcome back.";
  return <div className="mx-auto flex min-h-[70vh] max-w-[1100px] items-center justify-center px-5 py-14"><div className="w-full max-w-[440px]"><div className="mb-7"><BackToShop /></div><p className="text-[10px] uppercase tracking-[.2em] text-[#818376]">Your AuraNest</p><h1 className="serif mt-3 text-4xl">{title}</h1><form onSubmit={submit} className="mt-8 space-y-4">{mode === "register" && <input name="name" required placeholder="Your name" className="w-full border border-[#dedbd2] bg-transparent px-4 py-4 text-sm outline-none focus:border-[#59624b]" />}<input name="email" required type="email" value={email} onChange={(event) => setEmail(event.target.value)} placeholder="Email address" className="w-full border border-[#dedbd2] bg-transparent px-4 py-4 text-sm outline-none focus:border-[#59624b]" />{mode !== "reset" && <input name="password" required type="password" minLength="8" placeholder="Password (at least 8 characters)" className="w-full border border-[#dedbd2] bg-transparent px-4 py-4 text-sm outline-none focus:border-[#59624b]" />}<button className="w-full bg-[#59624b] py-4 text-[10px] uppercase tracking-[.16em] text-white">{mode === "register" ? "Create your account" : mode === "reset" ? "Send reset link" : "Sign in"}</button></form>{error && <p role="alert" className="mt-4 text-sm text-[#4A4A4A]">{error}</p>}{success && <p role="status" className="mt-4 text-sm text-[#59624b]">{success}</p>}{(error === "Please verify your email first. Check your inbox." || resending) && mode === "login" && <button type="button" disabled={resending} onClick={resendVerification} className="mt-3 text-sm font-medium text-[#E8C87E] underline underline-offset-4 disabled:opacity-60">{resending ? "Sendingâ€¦" : "Resend Verification Email"}</button>}{resendMessage && <p role="status" className="mt-3 text-sm text-[#59624b]">{resendMessage}</p>}<div className="mt-5 flex justify-between text-xs text-[#73736a]"><button onClick={() => changeMode(mode === "login" ? "register" : "login")}>{mode === "register" ? "Already have an account? Sign in" : "New here? Create an account"}</button>{mode !== "reset" && <button onClick={() => changeMode("reset")}>Forgot password?</button>}</div></div></div>;
}

function VerifyEmailPage() {
  const params = new URLSearchParams(window.location.search);
  const uid = params.get("uid") || "";
  const token = params.get("token") || "";
  const [status, setStatus] = useState("checking");
  const [email, setEmail] = useState("");
  const [resendMessage, setResendMessage] = useState("");
  const [resendError, setResendError] = useState("");
  const [resending, setResending] = useState(false);

  useEffect(() => {
    let active = true;
    if (!uid || !token) {
      setStatus("error");
      return () => { active = false; };
    }
    setStatus("checking");
    api("/verify-email/", {
      method: "POST",
      body: JSON.stringify({ uid, token }),
    }).then(() => {
      if (active) setStatus("success");
    }).catch(() => {
      if (active) setStatus("error");
    });
    return () => { active = false; };
  }, [uid, token]);

  const resend = async (event) => {
    event.preventDefault();
    setResendError("");
    setResendMessage("");
    setResending(true);
    try {
      const result = await api("/resend-verification/", {
        method: "POST",
        body: JSON.stringify({ email }),
      });
      setResendMessage(result.detail);
    } catch (requestError) {
      setResendError(requestError.message);
    } finally {
      setResending(false);
    }
  };

  return <div className="mx-auto flex min-h-[65vh] max-w-[500px] items-center justify-center px-5 py-14"><div className="w-full rounded-2xl bg-[#fff7f2] p-7 sm:p-9">
    {status === "checking" && <p role="status" className="text-sm text-[#4A4A4A]">Verifying your emailâ€¦</p>}
    {status === "success" && <div role="status"><h1 className="serif text-3xl">Email verified successfully!</h1><p className="mt-3 text-sm text-[#4A4A4A]">You can now login to your AuraNest account.</p><Link to="/login" className="mt-6 inline-flex bg-[#E8C87E] px-6 py-3 text-sm text-white">Go to Login</Link></div>}
    {status === "error" && <div><h1 className="serif text-3xl">Invalid or expired link</h1><p className="mt-3 text-sm text-[#4A4A4A]">Request a fresh verification link to continue.</p><form onSubmit={resend} className="mt-6 space-y-4"><input required type="email" value={email} onChange={(event) => setEmail(event.target.value)} placeholder="Email address" className="w-full border border-[#dedbd2] bg-transparent px-4 py-3 text-sm" /><button disabled={resending} className="w-full bg-[#E8C87E] px-6 py-3 text-sm text-white disabled:opacity-60">{resending ? "Sendingâ€¦" : "Resend Verification Email"}</button></form>{resendMessage && <p role="status" className="mt-4 text-sm text-[#59624b]">{resendMessage}</p>}{resendError && <p role="alert" className="mt-4 text-sm text-[#4A4A4A]">{resendError}</p>}</div>}
  </div></div>;
}

function ResetPasswordPage() {
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const params = new URLSearchParams(window.location.search);
  const submit = async (event) => {
    event.preventDefault(); setMessage(""); setError("");
    const form = new FormData(event.currentTarget);
    try {
      const result = await api("/auth/password-reset/confirm/", { method: "POST", body: JSON.stringify({ uid: params.get("uid"), token: params.get("token"), password: form.get("password") }) });
      setMessage(result.detail);
    } catch (err) { setError(err.message); }
  };
  return <div className="mx-auto flex min-h-[65vh] max-w-[500px] items-center justify-center px-5 py-14"><div className="w-full"><p className="text-[10px] uppercase tracking-[.2em] text-[#818376]">A fresh start</p><h1 className="serif mt-3 text-4xl">Choose a new password.</h1><form onSubmit={submit} className="mt-8 space-y-4"><input required type="password" name="password" minLength="8" placeholder="New password (at least 8 characters)" className="w-full border border-[#dedbd2] bg-transparent px-4 py-4 text-sm" /><button className="w-full bg-[#59624b] py-4 text-[10px] uppercase tracking-widest text-white">Update password</button></form>{error && <p role="alert" className="mt-4 text-sm text-[#4A4A4A]">{error}</p>}{message && <div role="status" className="mt-4 text-sm text-[#59624b]">{message}<Link to="/login" className="ml-2 underline">Sign in</Link></div>}</div></div>;
}

function AccountPage() {
  const [profile, setProfile] = useState(null);
  const [orders, setOrders] = useState([]);
  const [addresses, setAddresses] = useState([]);
  const [addressDraft, setAddressDraft] = useState(emptyAddress());
  const [editingAddressId, setEditingAddressId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const user = (() => { try { return JSON.parse(localStorage.getItem("auranest_user") || "null"); } catch { return null; } })();
  const highlightedOrder = new URLSearchParams(window.location.search).get("order");
  const loadAccount = async () => {
    setLoading(true);
    setError("");
    try {
      const [accountProfile, accountOrders, savedAddresses] = await Promise.all([api("/account/profile/"), api("/orders/mine/"), api("/addresses/")]);
      setProfile(accountProfile);
      setOrders(accountOrders);
      setAddresses(savedAddresses);
    } catch (requestError) { setError(requestError.message); }
    finally { setLoading(false); }
  };
  useEffect(() => {
    if (localStorage.getItem("auranest_token")) loadAccount();
    else setLoading(false);
  }, []);
  const saveProfile = async (event) => {
    event.preventDefault();
    setBusy(true); setError(""); setMessage("");
    const form = new FormData(event.currentTarget);
    try {
      const updated = await api("/account/profile/", { method: "PATCH", body: JSON.stringify({ first_name: form.get("first_name"), last_name: form.get("last_name"), email: form.get("email") }) });
      setProfile(updated);
      localStorage.setItem("auranest_user", JSON.stringify({ ...user, ...updated }));
      setMessage("Your account details have been saved.");
    } catch (requestError) { setError(requestError.message); }
    finally { setBusy(false); }
  };
  const saveAddress = async (event) => {
    event.preventDefault();
    setBusy(true); setError(""); setMessage("");
    const form = new FormData(event.currentTarget);
    const payload = {
      label: form.get("label"), full_name: form.get("full_name"), phone: form.get("phone"),
      address: form.get("address"), city: form.get("city"), postal_code: form.get("postal_code"),
      is_default: form.get("is_default") === "on",
    };
    try {
      await api(editingAddressId ? `/addresses/${editingAddressId}/` : "/addresses/", { method: editingAddressId ? "PATCH" : "POST", body: JSON.stringify(payload) });
      setAddressDraft(emptyAddress());
      setEditingAddressId(null);
      setAddresses(await api("/addresses/"));
      setMessage("Your address has been saved.");
    } catch (requestError) { setError(requestError.message); }
    finally { setBusy(false); }
  };
  const editAddress = (saved) => {
    setEditingAddressId(saved.id);
    setAddressDraft({ ...saved });
  };
  const deleteAddress = async (id) => {
    setError(""); setMessage("");
    try {
      await api(`/addresses/${id}/`, { method: "DELETE" });
      setAddresses((items) => items.filter((item) => item.id !== id));
      setMessage("Address removed.");
    } catch (requestError) { setError(requestError.message); }
  };
  const signOut = () => {
    localStorage.removeItem("auranest_token"); localStorage.removeItem("auranest_refresh"); localStorage.removeItem("auranest_user");
    location.assign("/");
  };
  if (!user) return <div className="mx-auto min-h-[55vh] max-w-4xl px-5 py-24 text-center"><h1 className="serif text-4xl">Your little corner.</h1><p className="mt-4 text-sm text-[#73736a]">Sign in to see your orders and account details.</p><Link to="/login" className="mt-7 inline-block bg-[#59624b] px-8 py-4 text-[10px] uppercase tracking-widest text-white">Sign in</Link></div>;
  return <div className="mx-auto min-h-[60vh] max-w-[1000px] px-5 py-14 sm:px-8 md:py-20">
    <div className="flex flex-wrap items-end justify-between gap-4"><div><p className="text-[10px] uppercase tracking-[.2em] text-[#818376]">Your AuraNest</p><h1 className="serif mt-3 text-4xl">Hello, {profile?.first_name || user.first_name || user.email?.split("@")[0]}.</h1></div><button onClick={signOut} className="text-xs underline">Sign out</button></div>
    {highlightedOrder && orders.some((order) => order.order_number === highlightedOrder) && <div role="status" className="mt-7 flex flex-wrap items-center justify-between gap-4 border border-[#e2c7b9] bg-[#f7ebe4] p-5 text-sm"><span>Thank you. Order <strong>{highlightedOrder}</strong> is confirmed.</span><Link to={`/track-order?number=${encodeURIComponent(highlightedOrder)}`} className="inline-flex min-h-11 items-center gap-2 rounded-sm bg-[var(--brand)] px-5 py-3 font-medium text-white transition hover:brightness-90 focus-visible:outline-white">View Tracking<ArrowRight size={16} /></Link></div>}
    {error && <p role="alert" className="mt-5 text-sm text-[#4A4A4A]">{error}</p>}{message && <p role="status" className="mt-5 text-sm text-[#59624b]">{message}</p>}
    {loading ? <p className="py-10 text-sm text-[#77776d]">Loading your accountâ€¦</p> : <>
      <section className="mt-10"><h2 className="serif border-b border-[#e6e3db] pb-4 text-2xl">Account details</h2><form onSubmit={saveProfile} className="mt-5 grid gap-4 sm:grid-cols-3">
        {[["first_name", "First name"], ["last_name", "Last name"], ["email", "Email address"]].map(([name, label]) => <label key={name} className="text-[10px] uppercase tracking-widest text-[#77776d]">{label}<input required={name === "email"} type={name === "email" ? "email" : "text"} name={name} defaultValue={profile?.[name] || ""} key={`${name}-${profile?.[name] || ""}`} className="mt-2 w-full border border-[#dedbd2] bg-transparent px-3 py-3 text-sm normal-case tracking-normal" /></label>)}
        <button disabled={busy} className="bg-[#59624b] px-6 py-3 text-[10px] uppercase tracking-widest text-white disabled:opacity-50 sm:col-span-3">Save details</button>
      </form></section>
      <section className="mt-12"><h2 className="serif border-b border-[#e6e3db] pb-4 text-2xl">Your addresses</h2>
        {addresses.map((saved) => <article key={saved.id} className="mt-4 flex flex-wrap items-start justify-between gap-4 border border-[#e5e2da] p-5 text-sm"><div><p className="font-medium">{saved.label} {saved.is_default && <span className="ml-2 text-[9px] uppercase tracking-widest text-[#59624b]">Default</span>}</p><p className="mt-2">{saved.full_name} Â· {saved.phone}</p><p className="mt-1 text-[#77776d]">{saved.address}, {saved.city} {saved.postal_code}</p></div><div className="flex gap-4 text-xs"><button onClick={() => editAddress(saved)} className="underline">Edit</button><button onClick={() => deleteAddress(saved.id)} className="text-[#4A4A4A] underline">Remove</button></div></article>)}
        <form onSubmit={saveAddress} className="mt-5 grid gap-3 bg-[#f3f1ea] p-5 sm:grid-cols-2"><h3 className="serif text-xl sm:col-span-2">{editingAddressId ? "Edit address" : "Add a new address"}</h3>
          {[["label", "Label"], ["full_name", "Full name"], ["phone", "Phone"], ["address", "Street address"], ["city", "City"], ["postal_code", "PIN code"]].map(([name, label]) => <label key={name} className={`${name === "address" ? "sm:col-span-2" : ""} text-[9px] uppercase tracking-widest text-[#77776d]`}>{label}<input required name={name} defaultValue={addressDraft[name] || ""} key={`${editingAddressId || "new"}-${name}-${addressDraft[name] || ""}`} className="mt-2 w-full border border-[#dedbd2] bg-transparent px-3 py-3 text-sm normal-case tracking-normal" /></label>)}
          <label className="flex items-center gap-2 text-xs"><input type="checkbox" name="is_default" checked={Boolean(addressDraft.is_default)} onChange={(event) => setAddressDraft((current) => ({ ...current, is_default: event.target.checked }))} />Make this my default address</label>
          <div className="flex gap-3 sm:col-span-2"><button disabled={busy} className="bg-[#59624b] px-6 py-3 text-[10px] uppercase tracking-widest text-white disabled:opacity-50">{editingAddressId ? "Update address" : "Save address"}</button>{editingAddressId && <button type="button" onClick={() => { setEditingAddressId(null); setAddressDraft(emptyAddress()); }} className="px-4 text-xs underline">Cancel</button>}</div>
        </form>
      </section>
      <section className="mt-12"><h2 className="serif border-b border-[#e6e3db] pb-4 text-2xl">Your orders</h2>
        {orders.length ? orders.map((order) => <article key={order.id} className="border-b border-[#e6e3db] py-6"><div className="flex flex-wrap items-center justify-between gap-3"><div><p className="text-xs text-[#77776d]">{order.order_number} Â· {new Date(order.created_at).toLocaleDateString()}</p><p className="mt-2 text-sm">{order.status.replaceAll("_", " ")} Â· {order.payment_status}</p></div><div className="flex items-center gap-4"><span className="text-sm">{money(order.total)}</span><Link to={`/track-order?number=${order.order_number}`} className="text-xs underline">Track order</Link></div></div><OrderTimeline status={order.status} /><div className="mt-4 divide-y divide-[#e6e3db]">{order.items.map((item, index) => <div key={`${order.id}-${index}`} className="flex justify-between gap-3 py-3 text-xs"><span>{item.product_name} Ã— {item.quantity}</span><span>{money(Number(item.unit_price) * item.quantity)}</span></div>)}</div><div className="mt-3 flex justify-between text-xs text-[#77776d]"><span>Subtotal {money(order.subtotal)} Â· Delivery {money(order.shipping_fee)}{order.discount_amount > 0 && ` Â· Discount âˆ’${money(order.discount_amount)}`}</span><Link to={`/track-order?number=${order.order_number}`} className="underline">Order details</Link></div></article>) : <p className="py-8 text-sm text-[#77776d]">Your order history will appear here.</p>}
      </section>
    </>}
  </div>;
}

function TrackOrder() {
  const [order, setOrder] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const searchParams = new URLSearchParams(window.location.search);
  const requestedNumber = searchParams.get("number") || "";
  useEffect(() => {
    if (!requestedNumber || !localStorage.getItem("auranest_token")) return;
    let active = true;
    setLoading(true);
    api("/orders/mine/").then((orders) => {
      const found = orders.find((item) => item.order_number.toLowerCase() === requestedNumber.toLowerCase());
      if (active && found) setOrder(found);
      else if (active) setError("We couldnâ€™t find that order in your account.");
    }).catch((requestError) => { if (active) setError(requestError.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [requestedNumber]);
  const submit = async (event) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setLoading(true); setError("");
    try {
      setOrder(await api(`/orders/track/?number=${encodeURIComponent(form.get("number"))}&email=${encodeURIComponent(form.get("email"))}`));
    } catch (requestError) { setError(requestError.message); setOrder(null); }
    finally { setLoading(false); }
  };
  return <div className="mx-auto min-h-[60vh] max-w-[800px] px-5 py-14 md:py-20"><div className="mb-7 flex flex-wrap items-center justify-between gap-4"><div><p className="text-[10px] uppercase tracking-[.2em] text-[#818376]">Every step, homeward</p><h1 className="serif mt-3 text-5xl">Track an order</h1></div><BackToShop /></div>
    {!order && <form onSubmit={submit} className="mt-9 grid gap-4 sm:grid-cols-2"><input name="number" defaultValue={requestedNumber} required placeholder="Order number" className="border border-[#dedbd2] bg-transparent px-4 py-4 text-sm" /><input name="email" required type="email" placeholder="Email used at checkout" className="border border-[#dedbd2] bg-transparent px-4 py-4 text-sm" /><button disabled={loading} className="bg-[#59624b] py-4 text-[10px] uppercase tracking-widest text-white disabled:opacity-50 sm:col-span-2">{loading ? "Looking for your orderâ€¦" : "Find my order"}</button></form>}
    {error && <p role="alert" className="mt-5 text-sm text-[#4A4A4A]">{error}</p>}
    {loading && requestedNumber && <p className="mt-5 text-sm text-[#77776d]">Finding your orderâ€¦</p>}
    {order && <div className="mt-8 border border-[#e5e2da] bg-[#eeece5] p-6"><div className="flex flex-wrap justify-between gap-3"><div><h2 className="serif text-2xl">{order.order_number}</h2><p className="mt-2 text-xs text-[#77776d]">Placed {new Date(order.created_at).toLocaleDateString()}</p></div><span className="text-xs uppercase tracking-widest">{order.status.replaceAll("_", " ")}</span></div><OrderTimeline status={order.status} /><div className="mt-6 space-y-3 border-t border-[#d9d6cd] pt-5">{order.items.map((item, index) => <div key={`${order.order_number}-${index}`} className="flex justify-between gap-3 text-xs"><span>{item.product_name} Ã— {item.quantity}</span><span>{money(Number(item.unit_price) * item.quantity)}</span></div>)}</div><div className="mt-5 flex justify-between border-t border-[#d9d6cd] pt-4 text-sm"><span>Total</span><span>{money(order.total)}</span></div><p className="mt-3 text-xs text-[#77776d]">Payment: {order.payment_status}</p><button onClick={() => { setOrder(null); setError(""); }} className="mt-5 text-xs underline">Track another order</button></div>}
  </div>;
}

const ORDER_STEPS = [["placed", "Order placed"], ["processing", "Processing"], ["shipped", "Shipped"], ["out_for_delivery", "Out for delivery"], ["delivered", "Delivered"]];

function emptyAddress() {
  return { label: "Home", full_name: "", phone: "", address: "", city: "", postal_code: "", is_default: false };
}

function OrderTimeline({ status }) {
  const currentStep = ORDER_STEPS.findIndex(([value]) => value === status);
  if (status === "cancelled") return <p className="mt-5 border-l-2 border-[#D4C3A8] pl-3 text-xs text-[#4A4A4A]">This order was cancelled.</p>;
  return <ol aria-label="Order progress" className="mt-6 grid grid-cols-5 gap-1">
    {ORDER_STEPS.map(([value, label], index) => <li key={value} className="relative text-center">
      <span className={`relative z-10 mx-auto block h-3 w-3 rounded-full ${index <= currentStep ? "bg-[#59624b]" : "bg-[#d5d2c9]"}`} />
      {index < ORDER_STEPS.length - 1 && <span aria-hidden="true" className={`absolute left-1/2 top-[5px] h-[2px] w-full ${index < currentStep ? "bg-[#59624b]" : "bg-[#d5d2c9]"}`} />}
      <span className={`relative mt-2 block text-[8px] leading-3 sm:text-[10px] ${index <= currentStep ? "text-[#424a38]" : "text-[#8b8b82]"}`}>{label}</span>
    </li>)}
  </ol>;
}

function ContactPage({ config }) {
  const [message, setMessage] = useState(""); const [error, setError] = useState("");
  const submit = async (e) => { e.preventDefault(); const f = new FormData(e.currentTarget); try { await api("/contact/", { method: "POST", body: JSON.stringify({ name: f.get("name"), email: f.get("email"), message: f.get("message") }) }); setMessage("Your note is with us. Weâ€™ll be in touch soon."); e.currentTarget.reset(); } catch (err) { setError(err.message); } };
  return <div className="mx-auto grid max-w-[1100px] gap-12 px-5 py-14 sm:px-8 md:grid-cols-2 md:py-24"><div><p className="text-[10px] uppercase tracking-[.2em] text-[#818376]">A real person, just a note away</p><h1 className="serif mt-3 text-5xl">Letâ€™s talk.</h1><p className="mt-5 max-w-sm text-sm leading-7 text-[#707168]">Questions about a piece, an order, or simply want to say hello? Weâ€™re listening.</p><p className="mt-8 text-sm">{config.contact_email}</p><Link to="/track-order" className="mt-5 inline-block text-xs underline">Looking for your order?</Link><section className="mt-9 rounded-2xl bg-[#f7ebe4] p-5"><h2 className="serif text-xl">Find us around</h2><SocialLinks config={config} className="mt-4 text-[#51384a]" /></section></div><form onSubmit={submit} className="space-y-4 rounded-2xl bg-[#fff7f2] p-5 sm:p-7">{[["name", "Your name", "text"], ["email", "Email address", "email"]].map(([name, placeholder, type]) => <input key={name} name={name} required type={type} placeholder={placeholder} className="w-full border border-[#dedbd2] bg-transparent px-4 py-4 text-sm" />)}<textarea required name="message" rows="5" placeholder="How can we help?" className="w-full border border-[#dedbd2] bg-transparent px-4 py-4 text-sm" /><button className="bg-[#59624b] px-8 py-4 text-[10px] uppercase tracking-widest text-white">Send your note</button>{message && <p role="status" className="text-sm text-[#59624b]">{message}</p>}{error && <p role="alert" className="text-sm text-[#4A4A4A]">{error}</p>}</form></div>;
}

function ContentPage({ endpoint }) {
  const [page, setPage] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const loadPage = async () => {
    setLoading(true); setError("");
    try { setPage(await api(`/pages/${endpoint}/`)); }
    catch (requestError) { setError(requestError.message); }
    finally { setLoading(false); }
  };
  useEffect(() => { loadPage(); }, [endpoint]);
  return <div className="mx-auto min-h-[60vh] max-w-[850px] px-5 py-16 sm:px-8 md:py-24"><p className="text-[10px] uppercase tracking-[.2em] text-[#818376]">The AuraNest way</p>{loading ? <p className="mt-8 animate-pulse text-sm text-[#77776d]">Loading this pageâ€¦</p> : error ? <div role="alert" className="mt-8 border border-[#e5d7cf] bg-[#f3e7df] p-5 text-sm text-[#4A4A4A]"><p>We couldnâ€™t load this page: {error}</p><button onClick={loadPage} className="mt-3 underline">Try again</button></div> : <><h1 className="serif mt-3 text-5xl">{page.title}</h1><div className="mt-8 whitespace-pre-line text-sm leading-8 text-[#696a61]">{page.content}</div></>}</div>;
}

function SearchOverlay({ products, close }) {
  const [q, setQ] = useState("");
  const inputRef = useRef(null);
  const closeRef = useRef(close);
  useEffect(() => { closeRef.current = close; }, [close]);
  const results = products.filter((p) => p.name.toLowerCase().includes(q.toLowerCase())).slice(0, 5);
  useEffect(() => {
    inputRef.current?.focus();
    const handler = (event) => { if (event.key === "Escape") closeRef.current(); };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, []);
  return <div id="header-search" role="dialog" aria-label="Product search" className="absolute right-0 top-full z-50 mt-2 w-[min(360px,calc(100vw-2rem))] border border-[#e5e0d8] bg-[#fbf8f3] p-4 shadow-xl sm:p-5">
    <div className="flex items-center justify-between gap-3"><p className="text-[10px] uppercase tracking-[.16em] text-[#77736d]">Find a piece</p><button onClick={close} className="rounded-full p-2 text-[#55514d] transition hover:bg-[#eee7df]" aria-label="Close search"><X size={17} /></button></div>
    <label className="mt-2 flex items-center gap-3 border-b border-[#c9b8ab] py-3"><Search size={18} /><input ref={inputRef} value={q} onChange={(event) => setQ(event.target.value)} placeholder="Search the collection" className="min-w-0 flex-1 bg-transparent text-sm outline-none" /></label>
    {q && <div className="mt-2 max-h-[min(55vh,360px)] overflow-y-auto" aria-live="polite">{results.length ? results.map((p) => <Link onClick={close} to={`/product/${p.slug}`} key={p.id} className="flex items-center gap-3 border-b border-[#e5e2da] py-3"><StoreImage src={p.image} alt={p.name} className="h-12 w-10 object-cover" /><span className="min-w-0 flex-1 truncate text-sm">{p.name}</span><span className="whitespace-nowrap text-sm">{money(p.price)}</span></Link>) : <p className="py-5 text-sm text-[#77776d]">No pieces found just yet.</p>}</div>}
  </div>;
}

function AdminPage({ refresh, notify }) {
  const location = useLocation();
  const navigate = useNavigate();
  const [authenticated, setAuthenticated] = useState(false);
  const [tab, setTab] = useState("overview");
  const [data, setData] = useState({ settings: {}, draft_settings: {}, products: [], categories: [], pages: [], coupons: [], orders: [], customers: [], low_stock: [], sales_chart: [], stats: {} });
  const [error, setError] = useState("");
  const load = async () => { try { const result = await api("/admin/dashboard/"); setData(result); setAuthenticated(true); setError(""); } catch (e) { setError(e.message); } };
  useEffect(() => { if (localStorage.getItem("auranest_token")) load(); }, []);
  const login = async (e) => { e.preventDefault(); const f = new FormData(e.currentTarget); try { const result = await api("/auth/login/", { method: "POST", body: JSON.stringify({ email: f.get("email"), password: f.get("password") }) }); localStorage.setItem("auranest_token", result.access); localStorage.setItem("auranest_refresh", result.refresh); localStorage.setItem("auranest_user", JSON.stringify(result.user)); await load(); } catch (err) { setError(err.message); } };
  if (!authenticated) return <div className="mx-auto min-h-[65vh] max-w-[430px] px-5 py-20"><p className="text-[10px] uppercase tracking-[.2em]">AuraNest management</p><h1 className="serif mt-3 text-4xl">Admin sign in</h1><form onSubmit={login} className="mt-8 space-y-4"><input required type="email" name="email" placeholder="Admin email" className="w-full border border-[#dedbd2] bg-transparent px-4 py-4 text-sm" /><input required type="password" name="password" placeholder="Password" className="w-full border border-[#dedbd2] bg-transparent px-4 py-4 text-sm" /><button className="w-full bg-[#59624b] py-4 text-xs uppercase tracking-widest text-white">Sign in to dashboard</button>{error && <p role="alert" className="text-sm text-[#4A4A4A]">{error}</p>}</form></div>;
  const editor = location.pathname.match(/^\/admin\/(products|categories)\/(new|\d+)(?:\/edit)?\/?$/);
  if (editor) {
    const type = editor[1];
    const editing = editor[2] !== "new";
    const record = editing ? data[type].find((item) => String(item.id) === editor[2]) : null;
    return <AdminEntityEditor type={type} item={record} categories={data.categories} onCancel={() => navigate("/admin")} onSubmit={async (body) => {
      const path = `/admin/${type}/${editing ? `${editor[2]}/` : ""}`;
      await api(path, { method: editing ? "PATCH" : "POST", body: JSON.stringify(body) });
      await load(); await refresh(); notify(`${type === "products" ? "Product" : "Category"} saved`); navigate("/admin");
    }} />;
  }
  const tabs = [
    ["overview", "Overview", LayoutDashboard],
    ["products", "Products", Package],
    ["categories", "Categories", Shapes],
    ["orders", "Orders", ClipboardList],
    ["payments", "Payments", Tag],
    ["customers", "Customers", Users],
    ["promotions", "Promotions", Tag],
    ["customize", "Customize", SlidersHorizontal],
    ["pages", "Content pages", FileText],
  ];
  return <div className="min-h-[70vh] bg-[#efeee8]">
    <div className="mx-auto max-w-[1440px] px-5 py-8 sm:px-8 md:px-12">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div><p className="text-[10px] uppercase tracking-[.2em] text-[#818376]">Store management</p><h1 className="serif mt-2 text-4xl">Good things, in hand.</h1></div>
        <button onClick={() => { localStorage.removeItem("auranest_token"); localStorage.removeItem("auranest_refresh"); localStorage.removeItem("auranest_user"); setAuthenticated(false); }} className="text-xs underline">Sign out</button>
      </div>
      <div className="mt-8 grid gap-6 lg:grid-cols-[220px_minmax(0,1fr)]">
        <aside className="h-fit border border-[#dedbd2] bg-[#f8f6f1] p-2 lg:sticky lg:top-28">
          <nav aria-label="Admin sections" className="grid grid-cols-2 gap-1 sm:grid-cols-4 lg:grid-cols-1">
            {tabs.map(([id, label, Icon]) => <button key={id} onClick={() => setTab(id)} aria-pressed={tab === id} className={`flex items-center gap-3 px-3 py-3 text-left text-[10px] uppercase tracking-[.12em] transition ${tab === id ? "bg-[#59624b] text-white" : "text-[#5b5c54] hover:bg-[#eeece5]"}`}><Icon size={15} strokeWidth={1.6} />{label}</button>)}
          </nav>
        </aside>
        <div className="min-w-0"><AdminPanel tab={tab} data={data} reload={load} onSave={async (path, body, method = "PATCH") => { await api(path, { method, body: JSON.stringify(body) }); await load(); await refresh(); notify("Changes saved"); }} /></div>
      </div>
    </div>
  </div>;
}

function AdminPanel({ tab, data, reload, onSave }) {
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [logoBusy, setLogoBusy] = useState(false);
  const action = async (fn) => { setNotice(""); setError(""); try { await fn(); setNotice("Saved successfully."); } catch (e) { setError(e.message); } };
  if (tab === "overview") {
    const maxSales = Math.max(...data.sales_chart.map((month) => Number(month.sales)), 1);
    return <div className="py-8">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">{[["Sales", money(data.stats.sales)], ["Orders", data.stats.orders || 0], ["Customers", data.stats.customers || 0], ["Products", data.stats.products || 0]].map(([label, value]) => <div key={label} className="bg-[#f8f6f1] p-6"><p className="text-[10px] uppercase tracking-widest text-[#77776d]">{label}</p><p className="serif mt-3 text-3xl">{value}</p></div>)}</div>
      <div className="mt-8 grid gap-5 lg:grid-cols-[1.4fr_1fr]">
        <div className="bg-[#f8f6f1] p-6"><h2 className="serif text-2xl">Sales, over the last six months</h2><div className="mt-7 flex h-40 items-end gap-3">{data.sales_chart.map((month) => <div key={month.month} className="flex h-full flex-1 flex-col items-center justify-end gap-2"><div title={money(month.sales)} className="w-full max-w-12 bg-[#737b62]" style={{ height: `${Math.max(4, Number(month.sales) / maxSales * 100)}%` }} /><span className="text-[9px] text-[#77776d]">{new Date(month.month).toLocaleDateString(undefined, { month: "short" })}</span></div>)}{!data.sales_chart.length && <p className="mb-auto text-sm text-[#77776d]">Paid order activity will appear here.</p>}</div></div>
        <div className="bg-[#f8f6f1] p-6"><h2 className="serif text-2xl">Low stock</h2>{data.low_stock.slice(0, 6).map((product) => <div key={product.id} className="flex justify-between gap-3 border-b border-[#e6e3db] py-3 text-xs"><span>{product.name}</span><span className="text-[#4A4A4A]">{product.stock} left</span></div>)}{!data.low_stock.length && <p className="mt-5 text-sm text-[#77776d]">Everything is comfortably stocked.</p>}</div>
      </div>
      <div className="mt-8 bg-[#f8f6f1] p-6"><h2 className="serif text-2xl">Recent orders</h2>{data.orders.slice(0, 6).map((o) => <div key={o.id} className="flex flex-wrap justify-between gap-2 border-b border-[#e6e3db] py-4 text-xs"><span>{o.order_number}</span><span>{o.customer_email}</span><span>{money(o.total)}</span><span className="uppercase">{o.status}</span></div>)}{!data.orders.length && <p className="py-7 text-sm text-[#77776d]">Your latest orders will appear here.</p>}</div>
    </div>;
  }
  if (tab === "customize") {
    const fields = [["site_name", "Store name"], ["tagline", "Tagline"], ["announcement", "Announcement"], ["logo_url", "Logo image URL"], ["favicon_url", "Favicon URL"], ["font_family", "Typography font family"], ["hero_title", "Hero title"], ["hero_description", "Hero description"], ["hero_image", "Hero image URL"], ["hero_cta", "Hero button label"], ["hero_link", "Hero button link"], ["primary_color", "Primary color (#hex)"], ["accent_color", "Accent color (#hex)"], ["background_color", "Background color (#hex)"], ["delivery_fee", "Delivery fee (â‚¹)"], ["free_shipping_threshold", "Free shipping threshold (â‚¹)"], ["contact_email", "Contact email"], ["whatsapp_phone", "WhatsApp business phone (international format, starting with +)"], ["footer_note", "Footer note"], ["home_categories_title", "Homepage categories heading"], ["home_featured_title", "Homepage featured heading"], ["home_bestsellers_title", "Bestsellers heading"], ["home_new_arrivals_title", "New arrivals heading"], ["offer_title", "Offer banner heading"], ["offer_description", "Offer banner description"], ["offer_image", "Offer banner image URL"], ["offer_cta", "Offer button label"], ["offer_link", "Offer button link"], ["home_story_image", "Homepage story image URL"], ["home_story_title", "Homepage story heading"], ["home_story_description", "Homepage story description"], ["home_sections", "Visible homepage sections (comma-separated)"], ["navigation_links", "Navigation links (JSON list)"], ["footer_links", "Footer links (JSON list)"], ["home_benefits", "Homepage benefits (JSON list)"]];
    const jsonFields = ["navigation_links", "footer_links", "home_benefits"];
    const socialValues = data.draft_settings?.social_links ?? data.settings.social_links ?? {};
    const currentLogo = data.draft_settings?.logo_url ?? data.settings.logo_url ?? "";
    const uploadLogo = async (event) => {
      event.preventDefault();
      const formElement = event.currentTarget;
      const form = new FormData(formElement);
      setLogoBusy(true); setNotice(""); setError("");
      try {
        await api("/admin/settings/logo/", { method: "POST", body: form });
        await reload();
        formElement.reset();
        setNotice("Logo saved to your draft. Preview it, then publish your changes.");
      } catch (uploadError) { setError(uploadError.message); }
      finally { setLogoBusy(false); }
    };
    return <div className="max-w-4xl py-8">
      <div className="mb-5 flex flex-wrap items-center justify-between gap-4"><div><h2 className="serif text-2xl">Storefront settings</h2><p className="mt-1 text-xs text-[#77776d]">Save changes as a draft, preview them, then publish when ready.</p></div><div className="flex gap-4"><Link to="/?preview=1" target="_blank" className="text-xs underline">Preview draft</Link><button onClick={() => action(() => onSave("/admin/settings/reset/", {}, "POST"))} className="text-xs underline">Reset to defaults</button></div></div>
      <section className="mb-5 flex flex-wrap items-center gap-5 border border-[#dedbd2] bg-[#f8f6f1] p-5">
        <BrandLogo config={{ ...data.settings, logo_url: currentLogo }} />
        <form onSubmit={uploadLogo} className="min-w-[220px] flex-1">
          <label className="block text-xs font-medium">Upload a logo<input required type="file" name="logo" accept="image/png,image/jpeg,image/webp" className="mt-2 block w-full text-sm file:mr-3 file:border-0 file:bg-[#ead8ca] file:px-4 file:py-2" /></label>
          <p className="mt-2 text-xs text-[#77776d]">PNG, JPEG, or WebP; maximum 5 MB. Uploads are saved as a draft.</p>
          <button disabled={logoBusy} className="mt-3 bg-[#59624b] px-5 py-3 text-xs uppercase tracking-widest text-white disabled:opacity-50">{logoBusy ? "Uploadingâ€¦" : "Upload logo"}</button>
        </form>
      </section>
      <form onSubmit={(event) => {
        event.preventDefault();
        const form = new FormData(event.currentTarget);
        const payload = Object.fromEntries(form);
        try {
          payload.home_sections = String(payload.home_sections).split(",").map((value) => value.trim()).filter(Boolean);
          for (const name of jsonFields) payload[name] = JSON.parse(payload[name]);
          payload.social_links = Object.fromEntries(SOCIAL_NETWORKS.map((network) => [network, String(form.get(`social_${network}`) || "").trim()]));
          SOCIAL_NETWORKS.forEach((network) => { delete payload[`social_${network}`]; });
          const endpoint = event.nativeEvent.submitter?.value === "draft" ? "/admin/settings/draft/" : "/admin/settings/publish/";
          action(async () => {
            if (endpoint === "/admin/settings/publish/") {
              await onSave("/admin/settings/draft/", payload, "POST");
              await onSave(endpoint, {}, "POST");
            } else {
              await onSave(endpoint, payload, "POST");
            }
          });
        } catch (formError) { setError(`Invalid JSON or setting: ${formError.message}`); }
      }} className="grid gap-4 bg-[#f8f6f1] p-6 sm:grid-cols-2">
        {fields.map(([name, label]) => <label key={name} className="text-[10px] uppercase tracking-widest text-[#77776d] sm:col-span-2">{label}{["home_story_description", ...jsonFields].includes(name) ? <textarea name={name} rows={jsonFields.includes(name) ? 5 : 3} defaultValue={jsonFields.includes(name) ? JSON.stringify(data.draft_settings?.[name] ?? data.settings[name] ?? [], null, 2) : data.draft_settings?.[name] ?? data.settings[name] ?? ""} className="mt-2 w-full border border-[#dedbd2] bg-transparent px-3 py-3 text-sm normal-case tracking-normal" /> : <input name={name} type={["delivery_fee", "free_shipping_threshold"].includes(name) ? "number" : name === "whatsapp_phone" ? "tel" : "text"} inputMode={name === "whatsapp_phone" ? "tel" : undefined} min={["delivery_fee", "free_shipping_threshold"].includes(name) ? "0" : undefined} step={["delivery_fee", "free_shipping_threshold"].includes(name) ? "0.01" : undefined} defaultValue={name === "home_sections" ? (data.draft_settings?.[name] ?? data.settings[name] ?? []).join(", ") : data.draft_settings?.[name] ?? data.settings[name] ?? ""} className="mt-2 w-full border border-[#dedbd2] bg-transparent px-3 py-3 text-sm normal-case tracking-normal" />}</label>)}
        <fieldset className="sm:col-span-2"><legend className="text-xs font-medium uppercase tracking-widest">Social profiles</legend><div className="mt-3 grid gap-3 sm:grid-cols-2">{SOCIAL_NETWORKS.map((network) => <label key={network} className="text-xs capitalize text-[#77776d]">{network} URL<input name={`social_${network}`} type="url" defaultValue={isSocialProfileUrl(network, socialValues[network]) ? socialValues[network] : ""} placeholder="Paste the real profile URL when available" className="mt-2 w-full border border-[#dedbd2] bg-transparent px-3 py-3 text-sm normal-case tracking-normal" /></label>)}</div><p className="mt-2 text-xs text-[#77776d]">Leave a field empty until the real AuraNest profile exists. WhatsApp chat links use the business phone number above.</p></fieldset>
        <div className="flex flex-wrap gap-3 sm:col-span-2"><button value="draft" className="border border-[#59624b] px-6 py-4 text-xs uppercase tracking-widest">Save draft</button><button value="publish" className="bg-[#59624b] px-6 py-4 text-xs uppercase tracking-widest text-white">Publish draft</button></div>
        {notice && <p role="status" className="text-sm text-[#59624b] sm:col-span-2">{notice}</p>}{error && <p role="alert" className="text-sm text-[#4A4A4A] sm:col-span-2">{error}</p>}
      </form>
    </div>;
  }
  if (tab === "products") return <div className="py-8"><div className="mb-5 flex justify-between"><h2 className="serif text-2xl">Products</h2><Link to="/admin/products/new" className="bg-[#59624b] px-4 py-3 text-[10px] uppercase tracking-widest text-white">Add product</Link></div>{notice && <p role="status" className="mb-4 text-sm text-[#59624b]">{notice}</p>}{error && <p role="alert" className="mb-4 text-sm text-[#4A4A4A]">{error}</p>}{data.products.map((p) => <AdminRow key={p.id} title={p.name} detail={`${money(p.price)} Â· ${p.stock} in stock`} editTo={`/admin/products/${p.id}/edit`} onDelete={() => action(() => api(`/admin/products/${p.id}/`, { method: "DELETE" }).then(reload))} />)}</div>;
  if (tab === "categories") return <div className="py-8"><div className="mb-5 flex justify-between"><h2 className="serif text-2xl">Categories</h2><Link to="/admin/categories/new" className="bg-[#59624b] px-4 py-3 text-[10px] uppercase tracking-widest text-white">Add category</Link></div>{notice && <p role="status" className="mb-4 text-sm text-[#59624b]">{notice}</p>}{error && <p role="alert" className="mb-4 text-sm text-[#4A4A4A]">{error}</p>}{data.categories.map((c) => <AdminRow key={c.id} title={c.name} detail={c.slug} editTo={`/admin/categories/${c.id}/edit`} onDelete={() => action(() => api(`/admin/categories/${c.id}/`, { method: "DELETE" }).then(reload))} />)}</div>;
  if (tab === "pages") return <div className="max-w-3xl py-8"><h2 className="serif mb-5 text-2xl">Store pages</h2>{data.pages.map((page) => <form key={page.slug} onSubmit={(e) => { e.preventDefault(); const f = new FormData(e.currentTarget); action(() => onSave(`/admin/pages/${page.slug}/`, { title: f.get("title"), content: f.get("content") })); }} className="mb-5 bg-[#f8f6f1] p-5"><label className="text-[10px] uppercase tracking-widest">Page title<input name="title" defaultValue={page.title} className="mt-2 w-full border border-[#dedbd2] bg-transparent px-3 py-3 text-sm normal-case tracking-normal" /></label><label className="mt-4 block text-[10px] uppercase tracking-widest">Content<textarea name="content" rows="5" defaultValue={page.content} className="mt-2 w-full border border-[#dedbd2] bg-transparent px-3 py-3 text-sm normal-case tracking-normal" /></label><button className="mt-4 bg-[#59624b] px-5 py-3 text-[10px] uppercase tracking-widest text-white">Save {page.slug}</button></form>)}</div>;
  if (tab === "customers") return <div className="max-w-4xl py-8"><h2 className="serif mb-5 text-2xl">Customers</h2>{data.customers.map((customer) => <div key={customer.id} className="mb-2 flex flex-wrap justify-between gap-2 bg-[#f8f6f1] p-4 text-xs"><span>{customer.first_name || "Customer"}</span><span>{customer.email}</span><span>Joined {new Date(customer.date_joined).toLocaleDateString()}</span></div>)}</div>;
  if (tab === "promotions") return <div className="max-w-4xl py-8"><h2 className="serif mb-5 text-2xl">Coupons & offers</h2>{notice && <p role="status" className="mb-4 text-sm text-[#59624b]">{notice}</p>}{error && <p role="alert" className="mb-4 text-sm text-[#4A4A4A]">{error}</p>}<form onSubmit={(e) => { e.preventDefault(); const form = e.currentTarget; const f = new FormData(form); const body = { code: f.get("code"), discount_type: f.get("discount_type"), discount_value: f.get("discount_value"), minimum_order: f.get("minimum_order") || "0", usage_limit: f.get("usage_limit") || null, starts_at: f.get("starts_at") ? new Date(f.get("starts_at")).toISOString() : null, ends_at: f.get("ends_at") ? new Date(f.get("ends_at")).toISOString() : null, is_active: f.has("is_active") }; action(async () => { await onSave("/admin/coupons/", body, "POST"); form.reset(); }); }} className="mb-7 grid gap-3 bg-[#f8f6f1] p-5 sm:grid-cols-2"><input required name="code" placeholder="Coupon code" className="border border-[#dedbd2] bg-transparent p-3 text-xs" /><select name="discount_type" className="border border-[#dedbd2] bg-transparent p-3 text-xs"><option value="percent">Percentage</option><option value="fixed">Fixed amount</option></select><input required name="discount_value" type="number" min="0.01" step="0.01" placeholder="Discount amount / percent" className="border border-[#dedbd2] bg-transparent p-3 text-xs" /><input name="minimum_order" type="number" min="0" step="0.01" placeholder="Minimum order (â‚¹)" className="border border-[#dedbd2] bg-transparent p-3 text-xs" /><input name="usage_limit" type="number" min="1" placeholder="Usage limit (optional)" className="border border-[#dedbd2] bg-transparent p-3 text-xs" /><label className="flex items-center gap-2 text-xs"><input type="checkbox" name="is_active" defaultChecked />Active</label><button className="bg-[#59624b] py-3 text-[10px] uppercase tracking-widest text-white sm:col-span-2">Create coupon</button></form>{data.coupons.map((coupon) => <div key={coupon.id} className="mb-2 flex flex-wrap items-center justify-between gap-3 bg-[#f8f6f1] p-4 text-xs"><span className="font-semibold">{coupon.code}</span><span>{coupon.discount_type === "percent" ? `${coupon.discount_value}%` : money(coupon.discount_value)} off</span><span>{coupon.uses}{coupon.usage_limit ? ` / ${coupon.usage_limit}` : ""} uses</span><button onClick={() => action(() => api(`/admin/coupons/${coupon.id}/`, { method: "DELETE" }).then(reload))} className="text-[#4A4A4A] underline">Delete</button></div>)}</div>;
  if (tab === "payments") return <div className="max-w-5xl py-8"><h2 className="serif mb-5 text-2xl">Payments</h2>{data.orders.map((order) => <div key={order.id} className="mb-2 grid gap-2 bg-[#f8f6f1] p-4 text-xs sm:grid-cols-[1fr_1.5fr_1fr_1fr] sm:items-center"><span>{order.order_number}</span><span>{order.customer_email}</span><span>{order.payment_method === "cod" ? "Cash on Delivery" : "Razorpay"} Â· {order.payment_status}</span><span className="text-right">{money(order.total)}</span></div>)}{!data.orders.length && <p className="bg-[#f8f6f1] p-6 text-sm text-[#77776d]">Payment records appear here when an order is placed.</p>}</div>;
  return <div className="py-8"><h2 className="serif mb-5 text-2xl">Orders</h2>{notice && <p role="status" className="mb-4 text-sm text-[#59624b]">{notice}</p>}{error && <p role="alert" className="mb-4 text-sm text-[#4A4A4A]">{error}</p>}{data.orders.map((o) => <div key={o.id} className="mb-2 flex flex-wrap items-center justify-between gap-3 bg-[#f8f6f1] p-4"><div><p className="text-sm">{o.order_number}</p><p className="mt-1 text-[10px] text-[#77776d]">{o.customer_email} Â· {o.city}, {o.postal_code}</p><p className="mt-1 text-[10px] text-[#77776d]">{o.payment_method === "cod" ? "Cash on Delivery" : "Razorpay"} Â· {o.payment_status} Â· {money(o.total)}</p></div><select value={o.status} onChange={(e) => action(() => onSave(`/admin/orders/${o.id}/`, { status: e.target.value }))} className="border border-[#dedbd2] bg-transparent p-2 text-xs">{["placed", "processing", "shipped", "out_for_delivery", "delivered", "cancelled"].map((status) => <option key={status} value={status}>{status.replaceAll("_", " ")}</option>)}</select></div>)}</div>;
}
function AdminRow({ title, detail, editTo, onDelete }) { return <div className="mb-2 flex items-center justify-between bg-[#f8f6f1] p-4"><div><p className="text-sm">{title}</p><p className="mt-1 text-[10px] text-[#77776d]">{detail}</p></div><div className="flex gap-4"><Link to={editTo} className="text-xs underline">Edit</Link><button onClick={() => window.confirm(`Remove ${title}?`) && onDelete()} className="text-xs text-[#4A4A4A] underline">Delete</button></div></div>; }

function AdminEntityEditor({ type, item, categories, onCancel, onSubmit }) {
  const isProduct = type === "products";
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [imagePreview, setImagePreview] = useState(item?.image || "");
  const submit = async (e) => {
    e.preventDefault(); setError(""); setBusy(true);
    const f = new FormData(e.currentTarget);
    const body = isProduct ? {
      name: f.get("name"), category: Number(f.get("category")), description: f.get("description"),
      image: f.get("image"), price: f.get("price"), compare_at_price: f.get("compare_at_price") || null,
      stock: Number(f.get("stock")), badge: f.get("badge"), is_featured: f.has("is_featured"), is_bestseller: f.has("is_bestseller"), is_new_arrival: f.has("is_new_arrival"), is_visible: f.has("is_visible"),
    } : { name: f.get("name"), description: f.get("description"), image: f.get("image"), position: Number(f.get("position") || 0), is_visible: f.has("is_visible") };
    try { await onSubmit(body); } catch (err) { setError(err.message); setBusy(false); }
  };
  const fields = isProduct ? [["name", "Product name", "text"], ["image", "Product image URL", "url"], ["price", "Price (INR)", "number"], ["compare_at_price", "Original price (optional)", "number"], ["stock", "Stock quantity", "number"], ["badge", "Badge (optional)", "text"]] : [["name", "Category name", "text"], ["image", "Category image URL", "url"], ["position", "Display order", "number"]];
  return <div className="min-h-[70vh] bg-[#efeee8] px-5 py-10"><div className="mx-auto max-w-3xl"><button onClick={onCancel} className="mb-6 text-xs underline">â† Back to dashboard</button><h1 className="serif text-4xl">{item ? "Edit" : "Add"} {isProduct ? "product" : "category"}</h1><form onSubmit={submit} className="mt-7 grid gap-4 bg-[#f8f6f1] p-6 sm:grid-cols-2">{fields.map(([name, label, type]) => <label key={name} className="text-[10px] uppercase tracking-widest">{label}<input required={name !== "compare_at_price"} name={name} type={type} step={type === "number" ? "0.01" : undefined} defaultValue={item?.[name] ?? ""} onChange={name === "image" ? (event) => setImagePreview(event.target.value) : undefined} className="mt-2 w-full border border-[#dedbd2] bg-transparent px-3 py-3 text-sm normal-case tracking-normal" />{name === "image" && imagePreview && <img src={imagePreview} alt="Image preview" onError={(event) => { event.currentTarget.style.display = "none"; }} onLoad={(event) => { event.currentTarget.style.display = "block"; }} className="mt-3 h-40 w-full object-cover" />}</label>)}{isProduct && <label className="text-[10px] uppercase tracking-widest">Category<select required name="category" defaultValue={item?.category} className="mt-2 w-full border border-[#dedbd2] bg-transparent px-3 py-3 text-sm normal-case tracking-normal">{categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select></label>}<label className="text-[10px] uppercase tracking-widest sm:col-span-2">{isProduct ? "Description" : "Description (optional)"}<textarea required={isProduct} name="description" rows="4" defaultValue={item?.description || ""} className="mt-2 w-full border border-[#dedbd2] bg-transparent px-3 py-3 text-sm normal-case tracking-normal" /></label>{[["is_visible", "Visible on storefront", item?.is_visible ?? true], ...(isProduct ? [["is_featured", "Featured on home", item?.is_featured ?? false], ["is_bestseller", "Bestseller", item?.is_bestseller ?? false], ["is_new_arrival", "New arrival", item?.is_new_arrival ?? false]] : [])].map(([name, label, checked]) => <label key={name} className="flex items-center gap-2 text-xs"><input type="checkbox" name={name} defaultChecked={checked} />{label}</label>)}<div className="flex gap-3 sm:col-span-2"><button disabled={busy} className="bg-[#59624b] px-7 py-4 text-[10px] uppercase tracking-widest text-white disabled:opacity-50">{busy ? "Savingâ€¦" : "Save changes"}</button><button type="button" onClick={onCancel} className="px-5 text-xs underline">Cancel</button></div>{error && <p role="alert" className="text-sm text-[#4A4A4A] sm:col-span-2">{error}</p>}</form></div></div>;
}

function NotFound() { return <div className="mx-auto min-h-[55vh] max-w-3xl px-5 py-24 text-center"><h1 className="serif text-5xl">A little off the path.</h1><p className="mt-4 text-sm text-[#73736a]">We couldnâ€™t find the page you were looking for.</p><Link to="/" className="mt-7 inline-block border-b border-[#59624b] pb-1 text-xs uppercase tracking-widest">Back home</Link></div>; }

function Footer({ config }) {
  const footerLinks = config.footer_links?.length
    ? config.footer_links
    : [{ label: "Contact us", url: "/contact" }, { label: "Track an order", url: "/track-order" }, { label: "My account", url: "/account" }, { label: "Privacy", url: "/privacy" }, { label: "Terms", url: "/terms" }];
  const helpLinks = footerLinks.filter((item) => !["/contact", "/privacy", "/terms"].includes(item.url));
  const policyLinks = footerLinks.filter((item) => ["/privacy", "/terms"].includes(item.url));
  return <footer className="bg-[#353a31] text-[#eeece5]">
    <div className="mx-auto max-w-[1440px] px-5 py-12 sm:px-8 md:px-14 md:py-16">
      <div className="grid gap-10 border-b border-white/15 pb-10 sm:grid-cols-2 md:grid-cols-[1.5fr_1fr_1fr_1fr]">
        <div><Link to="/" className="inline-block"><BrandLogo config={config} light /></Link><p className="mt-3 max-w-xs text-xs leading-6 text-white/65">{config.footer_note}</p><a href={`mailto:${config.contact_email}`} className="mt-5 block text-xs text-white/75 hover:text-white">{config.contact_email}</a></div>
        <div><h3 className="text-[9px] uppercase tracking-[.2em] text-white/55">Explore</h3>{(config.navigation_links || []).map((item) => <Link key={item.url} to={item.url} className="mt-4 block text-xs text-white/80 hover:text-white">{item.label}</Link>)}</div>
        <div><h3 className="text-[9px] uppercase tracking-[.2em] text-white/55">A little help</h3>{helpLinks.map((item) => <Link key={item.url} to={item.url} className="mt-4 block text-xs text-white/80 hover:text-white">{item.label}</Link>)}</div>
        <div><h3 className="text-[9px] uppercase tracking-[.2em] text-white/55">The details</h3>{policyLinks.map((item) => <Link key={item.url} to={item.url} className="mt-4 block text-xs text-white/80 hover:text-white">{item.label}</Link>)}<h4 className="mt-5 text-[9px] uppercase tracking-[.2em] text-white/55">Connect with us</h4><SocialLinks config={config} className="mt-3 text-white/85" /></div>
      </div>
      <div className="flex flex-wrap justify-between gap-3 pt-5 text-[9px] uppercase tracking-[.14em] text-white/50"><span>Â© {new Date().getFullYear()} {config.site_name}. Made for home.</span><span>{config.tagline}</span></div>
    </div>
  </footer>;
}

export default App;

