<template>
  <div style="padding: 100px; text-align: center;">
    <el-card style="width: 300px; margin: 0 auto;">
      <h2>用户登录</h2>
      
      <el-button type="primary" @click="login">点击登录</el-button>
    </el-card>
  </div>
</template>

<script>
export default {
  name: "LoginPage",
  methods: {
    login() {
   
      this.$store.commit("login");
      
      this.$router.push("/");
   
      this.$message.success("登录成功！");
    },
  },
};
</script>