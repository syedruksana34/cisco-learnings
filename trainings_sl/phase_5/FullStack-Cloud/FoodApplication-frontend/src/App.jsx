import { useRef, useState } from 'react'
import {
  ArrowDown,
  ArrowRight,
  Check,
  ChevronDown,
  Clock3,
  Heart,
  MapPin,
  Minus,
  Plus,
  Search,
  ShoppingBag,
  Sparkles,
  Star,
  UtensilsCrossed,
  X,
} from 'lucide-react'
import './App.css'

const foodItems = [
  {
    id: 1,
    name: 'Hot honey pepperoni',
    restaurant: 'Little Oven Pizza Co.',
    category: 'Pizza',
    price: 16,
    rating: '4.9',
    time: '20–25 min',
    tag: 'Bestseller',
    image: 'photo-1571407970349-bc81e7e96d47',
    description: 'Cup-and-char pepperoni, hot honey, fresh basil.',
  },
  {
    id: 2,
    name: 'Crispy chicken stack',
    restaurant: 'Good Bird Kitchen',
    category: 'Burgers',
    price: 14,
    rating: '4.8',
    time: '15–20 min',
    tag: 'Crowd favorite',
    image: 'photo-1568901346375-23c9450c58cd',
    description: 'Buttermilk chicken, pickles, slaw, house sauce.',
  },
  {
    id: 3,
    name: 'Green goddess bowl',
    restaurant: 'Daily Greens',
    category: 'Bowls',
    price: 13,
    rating: '4.9',
    time: '10–15 min',
    tag: 'Plant-powered',
    image: 'photo-1512621776951-a57141f2eefd',
    description: 'Avocado, herby grains, crunchy greens, lemon tahini.',
  },
  {
    id: 4,
    name: 'Wild mushroom pie',
    restaurant: 'Little Oven Pizza Co.',
    category: 'Pizza',
    price: 18,
    rating: '4.7',
    time: '20–25 min',
    tag: 'Wood-fired',
    image: 'photo-1565299624946-b28f40a0ae38',
    description: 'Roasted mushrooms, whipped ricotta, thyme oil.',
  },
  {
    id: 5,
    name: 'The double smash',
    restaurant: 'Good Bird Kitchen',
    category: 'Burgers',
    price: 15,
    rating: '4.8',
    time: '15–20 min',
    tag: 'Local favorite',
    image: 'photo-1550547660-d9450f859349',
    description: 'Two crispy-edged patties, cheddar, onion jam.',
  },
  {
    id: 6,
    name: 'Strawberry cloud cake',
    restaurant: 'Sunday Something',
    category: 'Desserts',
    price: 9,
    rating: '4.9',
    time: '12–18 min',
    tag: 'Made today',
    image: 'photo-1565958011703-44f9829ba187',
    description: 'Vanilla sponge, ripe berries, soft mascarpone cream.',
  },
]

const categories = [
  { name: 'All', emoji: '✳' },
  { name: 'Pizza', emoji: '🍕' },
  { name: 'Burgers', emoji: '🍔' },
  { name: 'Bowls', emoji: '🥗' },
  { name: 'Desserts', emoji: '🍰' },
]

const imageUrl = (image, width = 720) =>
  `https://images.unsplash.com/${image}?auto=format&fit=crop&w=${width}&q=85`

function App() {
  const [activeCategory, setActiveCategory] = useState('All')
  const [searchTerm, setSearchTerm] = useState('')
  const [deliveryMode, setDeliveryMode] = useState('Delivery')
  const [favorites, setFavorites] = useState([])
  const [showFavorites, setShowFavorites] = useState(false)
  const [cart, setCart] = useState([])
  const [cartOpen, setCartOpen] = useState(false)
  const [toast, setToast] = useState('')
  const toastTimer = useRef(null)

  const notify = (message) => {
    window.clearTimeout(toastTimer.current)
    setToast(message)
    toastTimer.current = window.setTimeout(() => setToast(''), 2600)
  }

  const filteredItems = foodItems.filter((item) => {
    const matchesCategory = activeCategory === 'All' || item.category === activeCategory
    const matchesSearch = `${item.name} ${item.restaurant} ${item.description}`
      .toLowerCase()
      .includes(searchTerm.toLowerCase())
    const matchesFavorites = !showFavorites || favorites.includes(item.id)
    return matchesCategory && matchesSearch && matchesFavorites
  })

  const cartCount = cart.reduce((total, item) => total + item.quantity, 0)
  const cartTotal = cart.reduce((total, item) => total + item.price * item.quantity, 0)

  const addToCart = (food) => {
    setCart((currentCart) => {
      const existing = currentCart.find((item) => item.id === food.id)
      if (existing) {
        return currentCart.map((item) =>
          item.id === food.id ? { ...item, quantity: item.quantity + 1 } : item,
        )
      }
      return [...currentCart, { ...food, quantity: 1 }]
    })
    notify(`${food.name} added to your bag`)
  }

  const changeQuantity = (id, amount) => {
    setCart((currentCart) =>
      currentCart
        .map((item) =>
          item.id === id ? { ...item, quantity: item.quantity + amount } : item,
        )
        .filter((item) => item.quantity > 0),
    )
  }

  const toggleFavorite = (id) => {
    setFavorites((current) =>
      current.includes(id) ? current.filter((favorite) => favorite !== id) : [...current, id],
    )
  }

  const focusSearch = () => {
    document.getElementById('food-search')?.focus()
    document.getElementById('menu')?.scrollIntoView({ behavior: 'smooth' })
  }

  return (
    <div className="app-shell" id="top">
      <div className="announcement">
        <Sparkles size={14} aria-hidden="true" />
        <span>Your first delivery is on us</span>
        <span className="announcement-code">Use code FIRSTBITE</span>
        <ArrowRight size={14} aria-hidden="true" />
      </div>

      <header className="site-header">
        <a className="brand" href="#top" aria-label="Crumb home">
          <span className="brand-mark"><UtensilsCrossed size={19} strokeWidth={2.5} /></span>
          <span>crumb<span className="brand-period">.</span></span>
        </a>

        <div className="delivery-control" aria-label="Order method">
          <button
            className={deliveryMode === 'Delivery' ? 'mode-button active' : 'mode-button'}
            onClick={() => setDeliveryMode('Delivery')}
            type="button"
          >
            Delivery
          </button>
          <button
            className={deliveryMode === 'Pickup' ? 'mode-button active' : 'mode-button'}
            onClick={() => setDeliveryMode('Pickup')}
            type="button"
          >
            Pickup
          </button>
        </div>

        <div className="header-location">
          <MapPin size={17} aria-hidden="true" />
          <span><small>{deliveryMode === 'Delivery' ? 'Delivering to' : 'Pickup near'}</small>Brooklyn, NY</span>
          <ChevronDown size={15} aria-hidden="true" />
        </div>

        <nav className="desktop-nav" aria-label="Main navigation">
          <a className="nav-link active" href="#menu">Explore</a>
          <a className="nav-link" href="#offers">Offers</a>
        </nav>

        <button className="header-cart" onClick={() => setCartOpen(true)} type="button">
          <ShoppingBag size={18} aria-hidden="true" />
          <span>My bag</span>
          <span className="cart-count">{cartCount}</span>
        </button>
      </header>

      <main>
        <section className="hero-section" aria-labelledby="hero-title">
          <div className="hero-copy">
            <p className="eyebrow"><span className="eyebrow-line" /> GOOD FOOD, RIGHT AROUND YOU</p>
            <h1 id="hero-title">A little joy,<br />delivered <em>fresh.</em></h1>
            <p className="hero-description">The neighborhood spots you love, and the new favorites you haven’t found yet.</p>
            <div className="hero-actions">
              <a className="button button-primary" href="#menu">Explore the menu <ArrowRight size={17} /></a>
              <span className="delivery-note"><Clock3 size={15} /> Around 20–30 min</span>
            </div>
            <div className="hero-proof">
              <div className="avatar-stack" aria-hidden="true">
                <span>J</span><span>M</span><span>A</span>
              </div>
              <div><strong>4.9 out of 5</strong><span>from your local food people</span></div>
              <div className="proof-stars" aria-label="5 out of 5 stars"><Star size={13} fill="currentColor" /><Star size={13} fill="currentColor" /><Star size={13} fill="currentColor" /><Star size={13} fill="currentColor" /><Star size={13} fill="currentColor" /></div>
            </div>
          </div>
          <div className="hero-image-wrap">
            <img
              className="hero-image"
              src={imageUrl('photo-1571407970349-bc81e7e96d47', 1200)}
              alt="Freshly baked pepperoni pizza topped with basil"
            />
            <div className="hero-image-label">
              <span className="hero-label-icon"><Check size={16} /></span>
              <span><strong>Made for sharing</strong><small>Little Oven Pizza Co.</small></span>
              <span className="hero-label-rating"><Star size={13} fill="currentColor" /> 4.9</span>
            </div>
            <div className="hero-image-stamp"><span>GOOD<br />THINGS<br /><em>INSIDE</em></span><ArrowDown size={16} /></div>
          </div>
        </section>

        <section className="perks-row" aria-label="Why order with Crumb">
          <div><span className="perk-icon green"><Clock3 size={17} /></span><span><strong>Fast, thoughtful delivery</strong><small>From the best kitchens nearby</small></span></div>
          <div><span className="perk-icon yellow"><Sparkles size={17} /></span><span><strong>Good food, no guesswork</strong><small>Only spots we’d tell a friend about</small></span></div>
          <div><span className="perk-icon coral"><Heart size={17} /></span><span><strong>A little something back</strong><small>Every order earns Crumb points</small></span></div>
        </section>

        <section className="menu-section" id="menu" aria-labelledby="menu-title">
          <div className="section-heading">
            <div>
              <p className="eyebrow section-eyebrow">A GOOD PLACE TO START</p>
              <h2 id="menu-title">Cravings, covered<span>.</span></h2>
            </div>
            <a className="text-link" href="#offers">See today’s offers <ArrowRight size={15} /></a>
          </div>

          <div className="menu-tools">
            <div className="category-list" aria-label="Filter by food category">
              {categories.map((category) => (
                <button
                  className={activeCategory === category.name ? 'category-button selected' : 'category-button'}
                  key={category.name}
                  onClick={() => {
                    setActiveCategory(category.name)
                    setShowFavorites(false)
                  }}
                  type="button"
                >
                  <span className="category-emoji" aria-hidden="true">{category.emoji}</span>
                  {category.name}
                </button>
              ))}
            </div>
            <label className="search-box">
              <Search size={18} aria-hidden="true" />
              <input
                id="food-search"
                onChange={(event) => setSearchTerm(event.target.value)}
                placeholder="Find your next favorite"
                type="search"
                value={searchTerm}
              />
              <kbd>/</kbd>
            </label>
          </div>

          <div className="results-heading">
            <p>{showFavorites ? 'Your saved favorites' : 'Good things near you'} <span>{filteredItems.length} picks</span></p>
            <button
              className={showFavorites ? 'favorites-filter selected' : 'favorites-filter'}
              onClick={() => setShowFavorites((current) => !current)}
              type="button"
            >
              <Heart size={15} fill={showFavorites ? 'currentColor' : 'none'} />
              {showFavorites ? 'Show everything' : 'Your favorites'}
            </button>
          </div>

          {filteredItems.length > 0 ? (
            <div className="food-grid">
              {filteredItems.map((item) => (
                <article className="food-card" key={item.id}>
                  <div className="food-image-wrap">
                    <img src={imageUrl(item.image)} alt={item.name} loading="lazy" />
                    <span className="food-tag">{item.tag}</span>
                    <button
                      aria-label={favorites.includes(item.id) ? `Remove ${item.name} from favorites` : `Add ${item.name} to favorites`}
                      className={favorites.includes(item.id) ? 'favorite-button is-favorite' : 'favorite-button'}
                      onClick={() => toggleFavorite(item.id)}
                      type="button"
                    >
                      <Heart size={17} fill={favorites.includes(item.id) ? 'currentColor' : 'none'} />
                    </button>
                  </div>
                  <div className="food-card-body">
                    <div className="food-title-row"><h3>{item.name}</h3><span className="food-rating"><Star size={13} fill="currentColor" /> {item.rating}</span></div>
                    <p className="food-restaurant">{item.restaurant}</p>
                    <p className="food-description">{item.description}</p>
                    <div className="food-card-footer">
                      <span className="food-price">${item.price}<small>.00</small></span>
                      <span className="food-time"><Clock3 size={13} /> {item.time}</span>
                      <button aria-label={`Add ${item.name} to bag`} className="add-button" onClick={() => addToCart(item)} type="button"><Plus size={17} /></button>
                    </div>
                  </div>
                </article>
              ))}
            </div>
          ) : (
            <div className="empty-results">
              <span className="empty-icon"><Search size={21} /></span>
              <h3>No bites found just yet</h3>
              <p>Try another search or take a look at all the good stuff.</p>
              <button className="button button-dark" onClick={() => { setSearchTerm(''); setActiveCategory('All'); setShowFavorites(false) }} type="button">Show all picks</button>
            </div>
          )}
        </section>

        <section className="offer-banner" id="offers">
          <div className="offer-icon"><Sparkles size={22} /></div>
          <div><p className="offer-kicker">A WELCOME TREAT</p><h2>Your first delivery is on us.</h2><p>Meet your new favorite neighborhood spots. We’ll take care of the delivery.</p></div>
          <div className="offer-code"><span>YOUR CODE</span><strong>FIRSTBITE</strong></div>
        </section>
      </main>

      <footer className="site-footer">
        <a className="brand footer-brand" href="#top"><span className="brand-mark"><UtensilsCrossed size={17} strokeWidth={2.5} /></span><span>crumb<span className="brand-period">.</span></span></a>
        <p>Good food brings us together.</p>
        <span>Made for the neighborhood <Heart size={13} fill="currentColor" /></span>
      </footer>

      <nav className="mobile-nav" aria-label="Mobile navigation">
        <a className="mobile-nav-item active" href="#top"><UtensilsCrossed size={19} /><span>Explore</span></a>
        <button className="mobile-nav-item" onClick={focusSearch} type="button"><Search size={19} /><span>Search</span></button>
        <button className={showFavorites ? 'mobile-nav-item active' : 'mobile-nav-item'} onClick={() => { setShowFavorites(true); document.getElementById('menu')?.scrollIntoView({ behavior: 'smooth' }) }} type="button"><Heart size={19} /><span>Saved</span></button>
        <button className="mobile-nav-item" onClick={() => setCartOpen(true)} type="button"><ShoppingBag size={19} /><span>Bag{cartCount > 0 ? ` (${cartCount})` : ''}</span></button>
      </nav>

      {cartCount > 0 && (
        <button className="mobile-cart-bar" onClick={() => setCartOpen(true)} type="button">
          <span><ShoppingBag size={17} /> View bag <span className="mobile-cart-count">{cartCount}</span></span>
          <span>${cartTotal}.00 <ArrowRight size={16} /></span>
        </button>
      )}

      {cartOpen && (
        <div className="cart-overlay" onMouseDown={(event) => { if (event.target === event.currentTarget) setCartOpen(false) }}>
          <aside aria-labelledby="cart-title" aria-modal="true" className="cart-drawer" role="dialog">
            <div className="cart-header">
              <div><p className="eyebrow section-eyebrow">THE GOOD STUFF</p><h2 id="cart-title">Your bag<span>.</span></h2></div>
              <button aria-label="Close bag" className="icon-button" onClick={() => setCartOpen(false)} type="button"><X size={20} /></button>
            </div>
            {cart.length > 0 ? (
              <>
                <div className="cart-items">
                  {cart.map((item) => (
                    <div className="cart-item" key={item.id}>
                      <img src={imageUrl(item.image, 240)} alt="" />
                      <div className="cart-item-info"><h3>{item.name}</h3><p>{item.restaurant}</p><strong>${item.price * item.quantity}.00</strong></div>
                      <div className="quantity-control">
                        <button aria-label={`Remove one ${item.name}`} onClick={() => changeQuantity(item.id, -1)} type="button"><Minus size={13} /></button>
                        <span>{item.quantity}</span>
                        <button aria-label={`Add one ${item.name}`} onClick={() => changeQuantity(item.id, 1)} type="button"><Plus size={13} /></button>
                      </div>
                    </div>
                  ))}
                </div>
                <div className="cart-summary">
                  <div><span>Subtotal</span><strong>${cartTotal}.00</strong></div>
                  <div><span>Delivery</span><strong className="free-delivery">On us</strong></div>
                  <div className="cart-total"><span>Total</span><strong>${cartTotal}.00</strong></div>
                  <button className="button button-primary checkout-button" onClick={() => { setCartOpen(false); notify('You’re all set. Checkout is coming soon!') }} type="button">Continue to checkout <ArrowRight size={17} /></button>
                  <p className="cart-footnote"><Check size={14} /> First delivery is free with code FIRSTBITE</p>
                </div>
              </>
            ) : (
              <div className="empty-cart"><span className="empty-icon"><ShoppingBag size={22} /></span><h3>Your bag is taking a breather</h3><p>Let’s find something worth staying in for.</p><button className="button button-primary" onClick={() => setCartOpen(false)} type="button">Explore the menu <ArrowRight size={16} /></button></div>
            )}
          </aside>
        </div>
      )}

      {toast && <div className="toast-message" role="status"><Check size={17} /> {toast}</div>}
    </div>
  )
}

export default App
