
import { createResource } from 'frappe-ui'
import { createRouter, createWebHistory } from 'vue-router'

export const router = createRouter({
  history: createWebHistory('/event_management'),
  routes: [
    {
      path: '/',
      redirect: '/events'
    },
    {
      path: '/register',
      component: () => import('./pages/Register.vue')
    },
    {
      path: '/events', 
      component: () => import('./pages/Home.vue')
    },
    {
      path: '/event/:name',   
      component: () => import('./pages/EventDetails.vue')
    },
    {
      path: '/book-ticket/:name',
      component: () => import('./pages/BookTicket.vue')
    },
    {
      path: '/ticket/:name',
      component: () => import('./pages/Ticket.vue') 
    },
    {
      path: '/booking',
      component: () => import('./pages/BookingConfirmation.vue')
    },
    {
      path: '/gate-scanner',
      component: () => import('./pages/GateScanner.vue')
    },
    { path: '/dashboard', 
      component: () => import('./pages/Dashboard.vue') 
    },
    {
      path: '/:path(.*)*',
      component: () => import('./pages/NotFound.vue')
    },
    { path: '/checkin-report',
       component: () => import('./pages/CheckinReport.vue') 
    },
    { path: '/my-registrations', 
      component: () => import('./pages/MyRegistrations.vue') },
  ],
})

router.beforeEach(async (to) => {
  const requiresAuthentication = [
    '/book-ticket/',
    '/booking',
    '/ticket/',
    '/my-registrations',
    '/gate-scanner',
  ].some(path => to.path.startsWith(path)) 

  if (!requiresAuthentication) {
    return true
  }

  const loggedInUser = await createResource({
    url: 'event_management.event_management.doctype.event_attendee.api.get_session_user',
    method: 'GET' 
  }).fetch() as string 

  if (loggedInUser === 'Guest') {
    return {
      path: '/register',
      query: { returnTo: to.fullPath } 
    }
  }

  return true
})
