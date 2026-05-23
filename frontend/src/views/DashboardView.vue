<template>
  <div class="dashboard-layout">
    <!-- Navbar -->
    <nav class="navbar">
      <div class="navbar-brand">
        <h1 class="logo-text">BookSwap</h1>
      </div>
      <div class="navbar-menu">
        <a href="#" @click.prevent="fetchCatalog" class="nav-link active">Catálogo</a>
        <a href="#" @click.prevent="openMyBooksModal" class="nav-link">Mis Libros</a>
        <a href="#" @click.prevent="openExchangesModal" class="nav-link">Solicitudes</a>
      </div>
      <div class="navbar-actions">
        <span class="user-greeting">Hola, {{ userName }}</span>
        <button @click="handleLogout" class="logout-btn">Cerrar Sesión</button>
      </div>
    </nav>

    <!-- Main Content -->
    <main class="main-content">
      <header class="section-header">
        <h2>Libros Disponibles para Intercambio</h2>
        <p>Encuentra tu próxima lectura y ofrece una tuya a cambio.</p>
      </header>

      <div v-if="isLoadingBooks" class="loading-state">
        <span class="spinner"></span>
        <p>Cargando catálogo...</p>
      </div>

      <div v-else-if="books.length === 0" class="empty-state">
        <p>No hay libros disponibles en este momento. ¡Sé el primero en añadir uno en "Mis Libros"!</p>
      </div>

      <div v-else class="books-grid">
        <div v-for="(book, index) in books" :key="book.id" class="book-card">
          <div class="book-cover-wrapper">
            <img :src="getCoverImage(index)" :alt="book.titulo" class="book-cover" />
            <span class="book-condition" :class="getConditionClass(book.condicion)">
              {{ book.condicion }}
            </span>
          </div>
          <div class="book-info">
            <h3 class="book-title">{{ book.titulo }}</h3>
            <p class="book-author">Por {{ book.autor }}</p>
            <p class="book-owner">Ofrecido por: <strong>{{ book.dueño }}</strong></p>
          </div>
          <div class="book-actions">
            <button @click="requestExchange(book.id)" class="request-btn">Solicitar Intercambio</button>
          </div>
        </div>
      </div>
    </main>

    <!-- Modal Mis Libros -->
    <div v-if="showMyBooksModal" class="modal-overlay" @click.self="closeMyBooksModal">
      <div class="modal-content">
        <div class="modal-header">
          <h2>Mis Libros</h2>
          <button @click="closeMyBooksModal" class="close-btn">&times;</button>
        </div>
        
        <div class="modal-body">
          <div class="add-book-section">
            <h3>Añadir Nuevo Libro</h3>
            <form @submit.prevent="addBook" class="add-book-form">
              <input type="text" v-model="newBook.titulo" placeholder="Título del libro" required class="glass-input" />
              <input type="text" v-model="newBook.autor" placeholder="Autor" required class="glass-input" />
              <select v-model="newBook.condicion" class="glass-input">
                <option value="Como Nuevo">Como Nuevo</option>
                <option value="Buen Estado">Buen Estado</option>
                <option value="Usado">Usado</option>
              </select>
              <button type="submit" class="submit-btn mini-btn">Añadir</button>
            </form>
          </div>

          <div class="my-books-list">
            <h3>Mi Colección</h3>
            <p v-if="isLoadingMyBooks" class="loading-text">Cargando tus libros...</p>
            <p v-else-if="myBooks.length === 0" class="empty-text">Aún no has añadido ningún libro.</p>
            <ul v-else class="book-list">
              <li v-for="book in myBooks" :key="book.id" class="list-item">
                <div class="list-item-info">
                  <strong>{{ book.titulo }}</strong> - {{ book.autor }}
                  <span class="badge">{{ book.estado }}</span>
                </div>
                <button @click="deleteBook(book.id)" class="delete-btn" v-if="book.estado === 'Disponible'">Eliminar</button>
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>

    <!-- Modal Solicitudes -->
    <div v-if="showExchangesModal" class="modal-overlay" @click.self="closeExchangesModal">
      <div class="modal-content">
        <div class="modal-header">
          <h2>Solicitudes de Intercambio</h2>
          <button @click="closeExchangesModal" class="close-btn">&times;</button>
        </div>
        
        <div class="modal-body">
          <div class="tabs">
            <button :class="['tab-btn', { active: activeTab === 'recibidas' }]" @click="activeTab = 'recibidas'">
              Recibidas
            </button>
            <button :class="['tab-btn', { active: activeTab === 'enviadas' }]" @click="activeTab = 'enviadas'">
              Enviadas
            </button>
          </div>

          <!-- Pestaña Recibidas -->
          <div v-if="activeTab === 'recibidas'" class="tab-content">
            <p v-if="isLoadingExchanges" class="loading-text">Cargando...</p>
            <p v-else-if="exchanges.recibidas.length === 0" class="empty-text">No tienes solicitudes recibidas.</p>
            <ul v-else class="book-list">
              <li v-for="req in exchanges.recibidas" :key="req.id" class="list-item flex-column">
                <div class="list-item-header">
                  <strong>{{ req.titulo_libro }}</strong>
                  <span class="badge status-badge">{{ req.estado }}</span>
                </div>
                <div class="list-item-body">
                  <p>Solicitado por: <strong>{{ req.otro_usuario }}</strong></p>
                  <p v-if="req.punto_encuentro" class="meeting-point">📍 {{ req.punto_encuentro }}</p>
                  <div class="action-buttons" v-if="req.estado === 'Solicitado'">
                    <button @click="acceptExchange(req.id)" class="submit-btn mini-btn success-btn">Aceptar</button>
                    <button @click="rejectExchange(req.id)" class="delete-btn">Rechazar</button>
                  </div>
                  <div class="action-buttons" v-if="req.estado === 'Aceptado'">
                    <button @click="completeExchange(req.id)" class="submit-btn mini-btn info-btn">Marcar Completado</button>
                  </div>
                </div>
              </li>
            </ul>
          </div>

          <!-- Pestaña Enviadas -->
          <div v-if="activeTab === 'enviadas'" class="tab-content">
            <p v-if="isLoadingExchanges" class="loading-text">Cargando...</p>
            <p v-else-if="exchanges.enviadas.length === 0" class="empty-text">No has enviado ninguna solicitud.</p>
            <ul v-else class="book-list">
              <li v-for="req in exchanges.enviadas" :key="req.id" class="list-item flex-column">
                <div class="list-item-header">
                  <strong>{{ req.titulo_libro }}</strong>
                  <span class="badge status-badge">{{ req.estado }}</span>
                </div>
                <div class="list-item-body">
                  <p>Propietario: <strong>{{ req.otro_usuario }}</strong></p>
                  <p v-if="req.punto_encuentro" class="meeting-point">📍 {{ req.punto_encuentro }}</p>
                  <div class="action-buttons" v-if="req.estado === 'Aceptado'">
                    <button @click="completeExchange(req.id)" class="submit-btn mini-btn info-btn">Marcar Completado</button>
                  </div>
                </div>
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue';
import { useRouter } from 'vue-router';

import cover1 from '@/assets/book_cover_1.png';
import cover2 from '@/assets/book_cover_2.png';
import cover3 from '@/assets/book_cover_3.png';

const covers = [cover1, cover2, cover3];

const router = useRouter();
const userName = ref('Usuario');
const books = ref([]);
const isLoadingBooks = ref(false);

// Modal Mis Libros
const showMyBooksModal = ref(false);
const myBooks = ref([]);
const isLoadingMyBooks = ref(false);
const newBook = ref({ titulo: '', autor: '', condicion: 'Buen Estado' });

// Modal Solicitudes
const showExchangesModal = ref(false);
const activeTab = ref('recibidas');
const exchanges = ref({ recibidas: [], enviadas: [] });
const isLoadingExchanges = ref(false);

const getToken = () => localStorage.getItem('token');

onMounted(() => {
  const userStr = localStorage.getItem('user');
  if (!getToken()) {
    router.push('/');
    return;
  }
  
  if (userStr) {
    try {
      const user = JSON.parse(userStr);
      if (user && user.nombre) {
        userName.value = user.nombre;
      }
    } catch (e) {
      console.error('Error parsing user data', e);
    }
  }
  
  fetchCatalog();
});

const getCoverImage = (index) => covers[index % covers.length];

const fetchCatalog = async () => {
  isLoadingBooks.value = true;
  try {
    const res = await fetch('/api/books', {
      headers: { 'Authorization': `Bearer ${getToken()}` }
    });
    if (res.ok) {
      books.value = await res.json();
    } else if (res.status === 401) {
      handleLogout();
    }
  } catch (err) {
    console.error(err);
  } finally {
    isLoadingBooks.value = false;
  }
};

const fetchMyBooks = async () => {
  isLoadingMyBooks.value = true;
  try {
    const res = await fetch('/api/books/me', {
      headers: { 'Authorization': `Bearer ${getToken()}` }
    });
    if (res.ok) {
      myBooks.value = await res.json();
    }
  } catch (err) {
    console.error(err);
  } finally {
    isLoadingMyBooks.value = false;
  }
};

const fetchExchanges = async () => {
  isLoadingExchanges.value = true;
  try {
    const res = await fetch('/api/exchanges', {
      headers: { 'Authorization': `Bearer ${getToken()}` }
    });
    if (res.ok) {
      exchanges.value = await res.json();
    }
  } catch (err) {
    console.error(err);
  } finally {
    isLoadingExchanges.value = false;
  }
};

const addBook = async () => {
  try {
    const res = await fetch('/api/books', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${getToken()}`
      },
      body: JSON.stringify(newBook.value)
    });
    if (res.ok) {
      newBook.value = { titulo: '', autor: '', condicion: 'Buen Estado' };
      fetchMyBooks();
    } else {
      alert('Error al añadir el libro');
    }
  } catch (err) {
    console.error(err);
  }
};

const deleteBook = async (id) => {
  if(!confirm("¿Seguro que deseas eliminar este libro?")) return;
  try {
    const res = await fetch(`/api/books/${id}`, {
      method: 'DELETE',
      headers: { 'Authorization': `Bearer ${getToken()}` }
    });
    if (res.ok) {
      fetchMyBooks();
    }
  } catch (err) {
    console.error(err);
  }
};

const requestExchange = async (libro_id) => {
  if(!confirm("¿Deseas solicitar este libro para intercambio?")) return;
  try {
    const res = await fetch('/api/exchanges', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${getToken()}`
      },
      body: JSON.stringify({ libro_id })
    });
    if (res.ok) {
      alert("Solicitud enviada con éxito.");
      fetchCatalog(); // Refresh catalog to remove the book (now pending)
    } else {
      let data = {};
      try { data = await res.json(); } catch(e) {}
      alert(data.mensaje || 'Error al solicitar el intercambio. ¿Reiniciaste el backend?');
    }
  } catch (err) {
    console.error(err);
    alert('Fallo de conexión. Por favor verifica que el backend esté actualizado y corriendo.');
  }
};

const acceptExchange = async (id) => {
  const punto = prompt("Introduce un punto de encuentro y hora para el intercambio (Ej: Plaza Central a las 3pm):");
  if (punto === null) return; // Cancelled
  updateExchangeStatus(id, "Aceptado", punto);
};

const rejectExchange = async (id) => {
  if(!confirm("¿Seguro que deseas rechazar esta solicitud? El libro volverá al catálogo.")) return;
  updateExchangeStatus(id, "Rechazado");
};

const completeExchange = async (id) => {
  if(!confirm("¿Confirmas que el intercambio se ha llevado a cabo satisfactoriamente?")) return;
  updateExchangeStatus(id, "Completado");
};

const updateExchangeStatus = async (id, estado, punto_encuentro = "") => {
  try {
    const res = await fetch(`/api/exchanges/${id}`, {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${getToken()}`
      },
      body: JSON.stringify({ estado, punto_encuentro })
    });
    if (res.ok) {
      fetchExchanges();
    } else {
      alert(`Error al cambiar el estado a ${estado}`);
    }
  } catch (err) {
    console.error(err);
  }
};

const openMyBooksModal = () => {
  showMyBooksModal.value = true;
  fetchMyBooks();
};

const closeMyBooksModal = () => {
  showMyBooksModal.value = false;
};

const openExchangesModal = () => {
  showExchangesModal.value = true;
  fetchExchanges();
};

const closeExchangesModal = () => {
  showExchangesModal.value = false;
};

const handleLogout = () => {
  localStorage.removeItem('token');
  localStorage.removeItem('user');
  router.push('/');
};

const getConditionClass = (condition) => {
  switch (condition) {
    case 'Como Nuevo': return 'condition-new';
    case 'Buen Estado': return 'condition-good';
    case 'Usado': return 'condition-used';
    default: return '';
  }
};
</script>

<style scoped>
.dashboard-layout {
  min-height: 100vh;
  background-color: var(--bg-color);
  color: var(--text-primary);
  display: flex;
  flex-direction: column;
}

.navbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 1rem 3rem;
  background-color: rgba(18, 18, 18, 0.8);
  backdrop-filter: blur(12px);
  border-bottom: 1px solid var(--border-color);
  position: sticky;
  top: 0;
  z-index: 100;
}

.logo-text {
  font-size: 1.8rem;
  font-weight: 700;
  background: linear-gradient(135deg, #fff, var(--primary-color));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  margin: 0;
}

.navbar-menu {
  display: flex;
  gap: 2rem;
}

.nav-link {
  color: var(--text-secondary);
  text-decoration: none;
  font-weight: 500;
  transition: color 0.3s ease;
  font-size: 1rem;
}

.nav-link:hover, .nav-link.active {
  color: var(--primary-color);
}

.navbar-actions {
  display: flex;
  align-items: center;
  gap: 1.5rem;
}

.user-greeting {
  font-weight: 500;
  color: #fff;
}

.logout-btn {
  background: transparent;
  border: 1px solid var(--border-color);
  color: var(--text-primary);
  padding: 0.5rem 1.2rem;
  border-radius: 8px;
  cursor: pointer;
  font-family: inherit;
  font-weight: 500;
  transition: all 0.2s ease;
}

.logout-btn:hover {
  background: rgba(255, 255, 255, 0.1);
  border-color: var(--text-secondary);
}

.main-content {
  flex: 1;
  padding: 3rem;
  max-width: 1400px;
  margin: 0 auto;
  width: 100%;
}

.section-header {
  margin-bottom: 3rem;
  text-align: center;
}

.section-header h2 {
  font-size: 2.5rem;
  margin-bottom: 0.5rem;
  color: #fff;
}

.section-header p {
  color: var(--text-secondary);
  font-size: 1.1rem;
}

.loading-state, .empty-state {
  text-align: center;
  padding: 4rem;
  color: var(--text-secondary);
}

.spinner {
  display: inline-block;
  width: 40px;
  height: 40px;
  border: 3px solid rgba(255,255,255,0.1);
  border-top-color: var(--primary-color);
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin-bottom: 1rem;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.books-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 2.5rem;
}

.book-card {
  background: var(--surface-color);
  border: 1px solid var(--border-color);
  border-radius: 16px;
  overflow: hidden;
  transition: transform 0.3s ease, box-shadow 0.3s ease;
  display: flex;
  flex-direction: column;
}

.book-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 15px 30px rgba(0, 0, 0, 0.4);
  border-color: rgba(252, 163, 17, 0.3);
}

.book-cover-wrapper {
  position: relative;
  width: 100%;
  height: 350px;
  overflow: hidden;
  background-color: #000;
}

.book-cover {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.5s ease;
}

.book-card:hover .book-cover {
  transform: scale(1.05);
}

.book-condition {
  position: absolute;
  top: 1rem;
  right: 1rem;
  padding: 0.3rem 0.8rem;
  border-radius: 20px;
  font-size: 0.8rem;
  font-weight: 600;
  backdrop-filter: blur(8px);
  box-shadow: 0 4px 10px rgba(0,0,0,0.3);
}

.condition-new { background: rgba(46, 204, 113, 0.8); color: #fff; }
.condition-good { background: rgba(52, 152, 219, 0.8); color: #fff; }
.condition-used { background: rgba(243, 156, 18, 0.8); color: #fff; }

.book-info {
  padding: 1.5rem;
  flex: 1;
}

.book-title {
  font-size: 1.3rem;
  font-weight: 600;
  margin-bottom: 0.5rem;
  color: #fff;
  line-height: 1.3;
}

.book-author {
  color: var(--primary-color);
  font-size: 0.95rem;
  margin-bottom: 1rem;
}

.book-owner {
  color: var(--text-secondary);
  font-size: 0.85rem;
}

.book-actions {
  padding: 0 1.5rem 1.5rem;
}

.request-btn {
  width: 100%;
  padding: 0.8rem;
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid var(--primary-color);
  color: var(--primary-color);
  border-radius: 8px;
  font-weight: 600;
  font-family: inherit;
  cursor: pointer;
  transition: all 0.3s ease;
}

.request-btn:hover {
  background: var(--primary-color);
  color: #121212;
}

/* Modal Styles */
.modal-overlay {
  position: fixed;
  top: 0; left: 0; width: 100%; height: 100%;
  background: rgba(0, 0, 0, 0.7);
  backdrop-filter: blur(5px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal-content {
  background: var(--bg-color);
  border: 1px solid var(--border-color);
  border-radius: 16px;
  width: 90%;
  max-width: 600px;
  max-height: 90vh;
  overflow-y: auto;
  box-shadow: 0 25px 50px -12px rgba(0,0,0,0.5);
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.5rem;
  border-bottom: 1px solid var(--border-color);
}

.modal-header h2 {
  margin: 0;
  color: #fff;
}

.close-btn {
  background: none;
  border: none;
  color: var(--text-secondary);
  font-size: 2rem;
  cursor: pointer;
  line-height: 1;
}

.close-btn:hover {
  color: #fff;
}

.modal-body {
  padding: 1.5rem;
}

.add-book-section, .my-books-list {
  margin-bottom: 2rem;
}

h3 {
  color: var(--primary-color);
  margin-bottom: 1rem;
}

.add-book-form {
  display: flex;
  gap: 1rem;
  flex-wrap: wrap;
}

.glass-input {
  flex: 1;
  min-width: 150px;
  padding: 0.8rem;
  background: var(--input-bg);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  color: var(--text-primary);
  outline: none;
}
.glass-input:focus {
  border-color: var(--primary-color);
}

.submit-btn.mini-btn {
  padding: 0.8rem 1.5rem;
  background: var(--primary-color);
  color: #000;
  border: none;
  border-radius: 8px;
  font-weight: 600;
  cursor: pointer;
  transition: transform 0.2s;
}
.submit-btn.mini-btn:hover {
  transform: translateY(-2px);
}
.success-btn { background: #2ecc71; color: #fff; }
.success-btn:hover { background: #27ae60; color: #fff;}
.info-btn { background: #3498db; color: #fff; }
.info-btn:hover { background: #2980b9; color: #fff; }

.book-list {
  list-style: none;
  padding: 0;
}

.list-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1rem;
  background: rgba(255,255,255,0.02);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  margin-bottom: 0.5rem;
}

.flex-column {
  flex-direction: column;
  align-items: flex-start;
  gap: 0.5rem;
}

.list-item-header {
  display: flex;
  justify-content: space-between;
  width: 100%;
  align-items: center;
}

.list-item-body {
  width: 100%;
  color: var(--text-secondary);
  font-size: 0.9rem;
}

.meeting-point {
  color: var(--primary-color);
  margin-top: 0.5rem;
  padding: 0.5rem;
  background: rgba(252, 163, 17, 0.1);
  border-radius: 6px;
}

.action-buttons {
  margin-top: 1rem;
  display: flex;
  gap: 0.5rem;
}

.list-item-info {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.badge {
  font-size: 0.75rem;
  padding: 0.2rem 0.5rem;
  background: rgba(255,255,255,0.1);
  border-radius: 12px;
}
.status-badge {
  background: rgba(52, 152, 219, 0.2);
  color: #3498db;
  border: 1px solid rgba(52, 152, 219, 0.5);
}

.delete-btn {
  background: rgba(231, 76, 60, 0.1);
  color: #e74c3c;
  border: 1px solid rgba(231, 76, 60, 0.3);
  padding: 0.4rem 0.8rem;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.2s;
  font-weight: 600;
}
.delete-btn:hover {
  background: #e74c3c;
  color: #fff;
}

/* Tabs */
.tabs {
  display: flex;
  gap: 1rem;
  margin-bottom: 1.5rem;
  border-bottom: 1px solid var(--border-color);
  padding-bottom: 0.5rem;
}
.tab-btn {
  background: none;
  border: none;
  color: var(--text-secondary);
  font-size: 1.1rem;
  font-weight: 600;
  cursor: pointer;
  padding: 0.5rem 1rem;
  transition: color 0.3s;
}
.tab-btn:hover {
  color: #fff;
}
.tab-btn.active {
  color: var(--primary-color);
  border-bottom: 2px solid var(--primary-color);
}

@media (max-width: 768px) {
  .navbar { flex-direction: column; gap: 1rem; padding: 1rem; }
  .main-content { padding: 2rem 1rem; }
}
</style>
