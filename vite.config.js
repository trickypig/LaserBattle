import { defineConfig } from 'vite'
import { attachRooms } from './server/rooms.js'

export default defineConfig({
  base: './',
  plugins: [{
    name: 'laserbattle-rooms',
    configureServer(server) {
      if (server.httpServer) attachRooms(server.httpServer)
    },
  }],
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.endsWith('/three/build/three.core.js')) return 'three-core'
          if (id.endsWith('/three/build/three.module.js')) return 'three-renderer'
        },
      },
    },
  },
})
