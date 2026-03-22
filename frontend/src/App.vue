<template>
  <div class="app">
    <header>
      <h1>PC转移动端自适应工具</h1>
      <p>一键将PC网页转换为移动端适配版本</p>
    </header>

    <!-- URL输入和文件上传区域 -->
    <div class="section">
      <h2>1. 输入URL或上传文件</h2>
      <div class="input-group">
        <input type="text" v-model="url" placeholder="请输入要抓取的URL地址" />
        <button @click="fetchUrl">抓取网页</button>
      </div>
      <div class="input-group">
        <input type="file" ref="fileInput" multiple @change="handleFileUpload" />
        <button class="secondary" @click="$refs.fileInput.click()">上传文件</button>
      </div>
    </div>

    <!-- 操作按钮区域 -->
    <div class="section" v-if="projectId">
      <h2>2. 操作工具</h2>
      <div class="buttons-group">
        <button @click="optimizeCode">优化代码</button>
        <button @click="showPathReplace = !showPathReplace">替换路径</button>
        <button @click="resetProject">重置项目</button>
        <button @click="showStyleOptions = !showStyleOptions">转换为移动端</button>
        <button class="success" @click="downloadProject">下载项目</button>
      </div>

      <!-- 路径替换表单 -->
      <div v-if="showPathReplace" class="path-replace">
        <input type="text" v-model="oldPath" placeholder="旧路径" />
        <input type="text" v-model="newPath" placeholder="新路径" />
        <button @click="replacePaths">执行替换</button>
      </div>

      <!-- 移动端风格选择 -->
      <div v-if="showStyleOptions" class="style-options">
        <div 
          v-for="style in styles" 
          :key="style.id" 
          class="style-option" 
          :class="{ selected: selectedStyle === style.id }"
          @click="selectedStyle = style.id"
        >
          {{ style.name }}
        </div>
        <button @click="convertToMobile">开始转换</button>
      </div>
    </div>

    <!-- 预览区域 -->
    <div class="section" v-if="projectId">
      <h2>3. 预览效果</h2>
      <div class="preview-container">
        <div class="preview-panel">
          <h3>PC端效果</h3>
          <iframe 
            class="preview-iframe" 
            :src="pcPreviewUrl" 
            sandbox="allow-same-origin allow-scripts"
          ></iframe>
        </div>
        <div class="preview-panel">
          <h3>移动端效果</h3>
          <div class="mobile-preview">
            <iframe 
              :src="mobilePreviewUrl" 
              sandbox="allow-same-origin allow-scripts"
            ></iframe>
          </div>
        </div>
      </div>
    </div>

    <!-- 源码预览区域 -->
    <div class="section" v-if="projectId">
      <h2>4. 源码预览</h2>
      <div class="preview-container">
        <div class="preview-panel">
          <h3>PC端源码</h3>
          <pre class="code-preview"><code>{{ htmlContent }}</code></pre>
        </div>
        <div class="preview-panel">
          <h3>移动端源码</h3>
          <pre class="code-preview"><code>{{ mobileHtmlContent || htmlContent }}</code></pre>
        </div>
      </div>
    </div>

    <!-- 状态消息 -->
    <div v-if="statusMessage" :class="['status-message', statusType]">
      {{ statusMessage }}
    </div>
  </div>
</template>

<script>
import { ref, computed } from 'vue'

export default {
  name: 'App',
  setup() {
    // 响应式数据
    const url = ref('')
    const projectId = ref('')
    const showPathReplace = ref(false)
    const showStyleOptions = ref(false)
    const oldPath = ref('')
    const newPath = ref('')
    const selectedStyle = ref(1)
    const statusMessage = ref('')
    const statusType = ref('')
    const mobilePath = ref('')
    const htmlContent = ref('')
    const mobileHtmlContent = ref('')

    // 移动端风格选项
    const styles = [
      { id: 1, name: '基础响应式' },
      { id: 2, name: '现代简约' },
      { id: 3, name: '移动优先' }
    ]

    // 预览URL计算属性
    const pcPreviewUrl = computed(() => {
      if (!projectId.value) return ''
      return `http://localhost:5000/static/projects/${projectId.value}/index.html`
    })

    const mobilePreviewUrl = computed(() => {
      if (!projectId.value || !mobilePath.value) return pcPreviewUrl.value
      return `http://localhost:5000/static/projects/${projectId.value}/${mobilePath.value}/index.html`
    })

    // 显示状态消息
    const showMessage = (message, type = 'success') => {
      statusMessage.value = message
      statusType.value = type
      setTimeout(() => {
        statusMessage.value = ''
      }, 3000)
    }

    // 抓取URL
    const fetchUrl = async () => {
      if (!url.value) {
        showMessage('请输入URL地址', 'error')
        return
      }

      try {
        const response = await fetch('http://localhost:5000/api/fetch', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({ url: url.value })
        })

        const data = await response.json()
        if (data.success) {
          projectId.value = data.project_id
          htmlContent.value = data.html
          showMessage('网页抓取成功')
        } else {
          showMessage(data.error, 'error')
        }
      } catch (error) {
        showMessage('抓取失败：' + error.message, 'error')
      }
    }

    // 处理文件上传
    const handleFileUpload = async (event) => {
      const files = event.target.files
      if (files.length === 0) return

      try {
        const formData = new FormData()
        for (let i = 0; i < files.length; i++) {
          formData.append('files', files[i])
        }

        const response = await fetch('http://localhost:5000/api/upload', {
          method: 'POST',
          body: formData
        })

        const data = await response.json()
        if (data.success) {
          projectId.value = data.project_id
          htmlContent.value = data.html
          showMessage('文件上传成功')
        } else {
          showMessage(data.error, 'error')
        }
      } catch (error) {
        showMessage('上传失败：' + error.message, 'error')
      }
    }

    // 优化代码
    const optimizeCode = async () => {
      if (!projectId.value) {
        showMessage('请先抓取网页或上传文件', 'error')
        return
      }

      try {
        const response = await fetch('http://localhost:5000/api/optimize', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({ project_id: projectId.value })
        })

        const data = await response.json()
        if (data.success) {
          showMessage('代码优化成功')
        } else {
          showMessage(data.error, 'error')
        }
      } catch (error) {
        showMessage('优化失败：' + error.message, 'error')
      }
    }

    // 替换路径
    const replacePaths = async () => {
      if (!projectId.value || !oldPath.value || !newPath.value) {
        showMessage('请填写完整的路径信息', 'error')
        return
      }

      try {
        const response = await fetch('http://localhost:5000/api/replace-paths', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            project_id: projectId.value,
            old_path: oldPath.value,
            new_path: newPath.value
          })
        })

        const data = await response.json()
        if (data.success) {
          showMessage('路径替换成功')
          oldPath.value = ''
          newPath.value = ''
          showPathReplace.value = false
        } else {
          showMessage(data.error, 'error')
        }
      } catch (error) {
        showMessage('替换失败：' + error.message, 'error')
      }
    }

    // 重置项目
    const resetProject = async () => {
      if (!projectId.value) {
        showMessage('请先抓取网页或上传文件', 'error')
        return
      }

      try {
        const response = await fetch('http://localhost:5000/api/reset', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({ project_id: projectId.value })
        })

        const data = await response.json()
        if (data.success) {
          showMessage('项目重置成功')
        } else {
          showMessage(data.error, 'error')
        }
      } catch (error) {
        showMessage('重置失败：' + error.message, 'error')
      }
    }

    // 转换为移动端
    const convertToMobile = async () => {
      if (!projectId.value) {
        showMessage('请先抓取网页或上传文件', 'error')
        return
      }

      try {
        const response = await fetch('http://localhost:5000/api/convert', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            project_id: projectId.value,
            style: selectedStyle.value
          })
        })

        const data = await response.json()
        if (data.success) {
          mobilePath.value = data.mobile_path
          mobileHtmlContent.value = data.mobile_html
          showMessage('移动端转换成功')
          showStyleOptions.value = false
        } else {
          showMessage(data.error, 'error')
        }
      } catch (error) {
        showMessage('转换失败：' + error.message, 'error')
      }
    }

    // 下载项目
    const downloadProject = () => {
      if (!projectId.value) {
        showMessage('请先抓取网页或上传文件', 'error')
        return
      }

      window.open(`http://localhost:5000/api/download/${projectId.value}`, '_blank')
    }

    return {
      url,
      projectId,
      showPathReplace,
      showStyleOptions,
      oldPath,
      newPath,
      selectedStyle,
      styles,
      statusMessage,
      statusType,
      mobilePath,
      htmlContent,
      mobileHtmlContent,
      pcPreviewUrl,
      mobilePreviewUrl,
      fetchUrl,
      handleFileUpload,
      optimizeCode,
      replacePaths,
      resetProject,
      convertToMobile,
      downloadProject
    }
  }
}
</script>

<style scoped>
.app {
  min-height: 100vh;
}

h2 {
  margin-bottom: 20px;
  color: #34495e;
  font-size: 20px;
}
</style>
