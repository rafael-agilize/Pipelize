<template>
  <div class="card-timeline">
    <!-- Add comment form -->
    <div class="card-timeline__add-comment">
      <textarea
        v-model="newComment"
        class="card-timeline__comment-input"
        :placeholder="$t('detail.commentPlaceholder')"
        rows="2"
        @keydown.ctrl.enter="submitComment"
        @keydown.meta.enter="submitComment"
      ></textarea>
      <div class="card-timeline__comment-actions">
        <button
          class="card-timeline__comment-submit"
          :disabled="!newComment.trim() || submitting"
          @click="submitComment"
        >
          {{ submitting ? $t('detail.saving') : $t('detail.addComment') }}
        </button>
      </div>
    </div>

    <!-- Timeline entries -->
    <div class="card-timeline__entries">
      <div
        v-for="entry in mergedTimeline"
        :key="entry._key"
        class="card-timeline__entry"
        :class="`card-timeline__entry--${entry.type}`"
      >
        <!-- History entry -->
        <template v-if="entry.type === 'history'">
          <div class="card-timeline__entry-icon">
            <span>{{ historyIcon(entry.event_type) }}</span>
          </div>
          <div class="card-timeline__entry-body">
            <div class="card-timeline__entry-meta">
              <span class="card-timeline__entry-user">{{ entry.user_name || 'System' }}</span>
              <span class="card-timeline__entry-time">{{ formatTime(entry.created_on) }}</span>
            </div>
            <div class="card-timeline__entry-text">
              {{ historyLabel(entry) }}
            </div>
          </div>
        </template>

        <!-- Comment entry -->
        <template v-else-if="entry.type === 'comment'">
          <div class="card-timeline__entry-icon card-timeline__entry-icon--comment">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="m3 21 1.9-5.7a8.5 8.5 0 1 1 3.8 3.8z"/>
            </svg>
          </div>
          <div class="card-timeline__entry-body">
            <div class="card-timeline__entry-meta">
              <span class="card-timeline__entry-user">{{ entry.user_name || 'Unknown' }}</span>
              <span class="card-timeline__entry-time">{{ formatTime(entry.created_on) }}</span>
            </div>
            <div class="card-timeline__entry-text card-timeline__entry-text--comment">
              {{ extractCommentText(entry.message) }}
            </div>
            <!-- Nested replies -->
            <div v-if="entry.replies && entry.replies.length > 0" class="card-timeline__replies">
              <div
                v-for="reply in entry.replies"
                :key="reply.id"
                class="card-timeline__reply"
              >
                <span class="card-timeline__entry-user">{{ reply.user_name || 'Unknown' }}</span>
                <span class="card-timeline__entry-time">{{ formatTime(reply.created_on) }}</span>
                <div class="card-timeline__entry-text">{{ extractCommentText(reply.message) }}</div>
              </div>
            </div>
            <!-- Reply button -->
            <button
              class="card-timeline__reply-btn"
              @click="startReply(entry)"
            >
              Reply
            </button>
            <!-- Reply input -->
            <div v-if="replyingTo === entry.id" class="card-timeline__reply-form">
              <textarea
                v-model="replyText"
                class="card-timeline__comment-input card-timeline__comment-input--small"
                placeholder="Write a reply..."
                rows="2"
                @keydown.ctrl.enter="submitReply(entry)"
                @keydown.meta.enter="submitReply(entry)"
              ></textarea>
              <div class="card-timeline__comment-actions">
                <button
                  class="card-timeline__comment-submit"
                  :disabled="!replyText.trim() || submittingReply"
                  @click="submitReply(entry)"
                >
                  {{ submittingReply ? $t('detail.saving') : 'Post Reply' }}
                </button>
                <button class="card-timeline__cancel-btn" @click="cancelReply">Cancel</button>
              </div>
            </div>
          </div>
        </template>
      </div>

      <!-- Empty state -->
      <div v-if="mergedTimeline.length === 0" class="card-timeline__empty">
        No activity yet.
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'CardDetailTimeline',

  props: {
    history: {
      type: Array,
      default: () => [],
    },
    comments: {
      type: Array,
      default: () => [],
    },
  },

  emits: ['add-comment', 'add-reply'],

  data() {
    return {
      newComment: '',
      submitting: false,
      replyingTo: null,
      replyText: '',
      submittingReply: false,
    }
  },

  computed: {
    mergedTimeline() {
      const entries = []

      for (const h of this.history) {
        entries.push({
          ...h,
          type: 'history',
          _key: `history-${h.id}`,
          _sortDate: new Date(h.created_on).getTime(),
        })
      }

      for (const c of this.comments) {
        if (!c.parent_id) {
          entries.push({
            ...c,
            type: 'comment',
            _key: `comment-${c.id}`,
            _sortDate: new Date(c.created_on).getTime(),
          })
        }
      }

      entries.sort((a, b) => b._sortDate - a._sortDate)

      return entries
    },
  },

  methods: {
    historyIcon(eventType) {
      const icons = {
        card_created: '+',
        phase_changed: '\u2192',
        field_edited: '\u270E',
        deleted: '\u2716',
        restored: '\u21A9',
        comment_added: '\u2709',
      }
      return icons[eventType] || '\u2022'
    },

    historyLabel(entry) {
      const type = entry.event_type
      const meta = entry.metadata || {}

      if (type === 'card_created') return this.$t('timeline.cardCreated')
      if (type === 'phase_changed') {
        return this.$t('timeline.phaseChanged', {
          from: meta.from_phase || '?',
          to: meta.to_phase || '?',
        })
      }
      if (type === 'field_edited') {
        return this.$t('timeline.fieldEdited', {
          field: meta.field_name || meta.field_id || 'field',
        })
      }
      if (type === 'deleted') return this.$t('timeline.deleted')
      if (type === 'restored') return this.$t('timeline.restored')
      return type
    },

    extractCommentText(message) {
      if (!message) return ''
      if (typeof message === 'string') return message
      if (typeof message === 'object') {
        if (message.ops) {
          return message.ops
            .filter((op) => typeof op.insert === 'string')
            .map((op) => op.insert)
            .join('')
            .trim()
        }
        if (message.content) {
          const extractText = (node) => {
            if (node.type === 'text') return node.text || ''
            if (node.content) return node.content.map(extractText).join('')
            return ''
          }
          return extractText(message).trim()
        }
        return JSON.stringify(message)
      }
      return String(message)
    },

    formatTime(dateStr) {
      if (!dateStr) return ''
      try {
        const d = new Date(dateStr)
        return d.toLocaleString(undefined, {
          month: 'short',
          day: 'numeric',
          hour: '2-digit',
          minute: '2-digit',
        })
      } catch (e) {
        return dateStr
      }
    },

    async submitComment() {
      if (!this.newComment.trim() || this.submitting) return
      this.submitting = true
      try {
        this.$emit('add-comment', { message: this.newComment.trim() })
        this.newComment = ''
      } finally {
        this.submitting = false
      }
    },

    startReply(comment) {
      this.replyingTo = comment.id
      this.replyText = ''
    },

    cancelReply() {
      this.replyingTo = null
      this.replyText = ''
    },

    async submitReply(comment) {
      if (!this.replyText.trim() || this.submittingReply) return
      this.submittingReply = true
      try {
        this.$emit('add-reply', {
          message: this.replyText.trim(),
          parentId: comment.id,
        })
        this.replyingTo = null
        this.replyText = ''
      } finally {
        this.submittingReply = false
      }
    },
  },
}
</script>

<style scoped>
.card-timeline {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.card-timeline__add-comment {
  border: 1.5px solid #e2e8f0;
  border-radius: 10px;
  overflow: hidden;
  transition: border-color 0.2s, box-shadow 0.2s;
}

.card-timeline__add-comment:focus-within {
  border-color: #0d9488;
  box-shadow: 0 0 0 3px rgba(13, 148, 136, 0.08);
}

.card-timeline__comment-input {
  width: 100%;
  border: none;
  outline: none;
  padding: 12px 14px;
  font-size: 1.3rem;
  font-family: inherit;
  resize: none;
  background: #ffffff;
  color: #0f172a;
  box-sizing: border-box;
}

.card-timeline__comment-input--small {
  font-size: 1.25rem;
  padding: 10px 12px;
}

.card-timeline__comment-input::placeholder {
  color: #94a3b8;
}

.card-timeline__comment-actions {
  display: flex;
  gap: 8px;
  padding: 8px 12px;
  background: #f8fafc;
  border-top: 1px solid #f1f5f9;
}

.card-timeline__comment-submit {
  padding: 6px 14px;
  font-size: 1.2rem;
  font-weight: 600;
  background: #0d9488;
  color: #ffffff;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.15s;
}

.card-timeline__comment-submit:hover:not(:disabled) {
  background: #0f766e;
}

.card-timeline__comment-submit:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.card-timeline__cancel-btn {
  padding: 6px 14px;
  font-size: 1.2rem;
  font-weight: 500;
  background: transparent;
  color: #64748b;
  border: 1.5px solid #e2e8f0;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.15s;
}

.card-timeline__cancel-btn:hover {
  background: #f1f5f9;
}

.card-timeline__entries {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.card-timeline__entry {
  display: flex;
  gap: 10px;
  align-items: flex-start;
}

.card-timeline__entry-icon {
  width: 26px;
  height: 26px;
  border-radius: 6px;
  background: #f1f5f9;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.1rem;
  font-weight: 700;
  color: #94a3b8;
  flex-shrink: 0;
  margin-top: 2px;
}

.card-timeline__entry-icon--comment {
  background: #f0fdfa;
  color: #0d9488;
}

.card-timeline__entry-body {
  flex: 1;
  min-width: 0;
}

.card-timeline__entry-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 3px;
  flex-wrap: wrap;
}

.card-timeline__entry-user {
  font-size: 1.2rem;
  font-weight: 600;
  color: #334155;
}

.card-timeline__entry-time {
  font-size: 1.1rem;
  color: #94a3b8;
  font-weight: 450;
}

.card-timeline__entry-text {
  font-size: 1.25rem;
  color: #475569;
  line-height: 1.5;
  word-break: break-word;
}

.card-timeline__entry-text--comment {
  color: #0f172a;
  background: #f8fafc;
  padding: 10px 12px;
  border-radius: 8px;
  border: 1px solid #f1f5f9;
  font-weight: 450;
}

.card-timeline__replies {
  margin-top: 8px;
  padding-left: 14px;
  border-left: 2px solid #e2e8f0;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.card-timeline__reply {
  font-size: 1.2rem;
}

.card-timeline__reply-btn {
  margin-top: 6px;
  font-size: 1.1rem;
  font-weight: 550;
  color: #0d9488;
  background: none;
  border: none;
  cursor: pointer;
  padding: 0;
  transition: opacity 0.15s;
}

.card-timeline__reply-btn:hover {
  opacity: 0.7;
}

.card-timeline__reply-form {
  margin-top: 8px;
  border: 1.5px solid #e2e8f0;
  border-radius: 8px;
  overflow: hidden;
}

.card-timeline__empty {
  font-size: 1.25rem;
  color: #94a3b8;
  text-align: center;
  padding: 20px;
  font-weight: 450;
}
</style>
